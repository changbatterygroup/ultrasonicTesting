'''
Code for running pulser
Each function has separate handling depending on whether pulserType = 'standard' or 'tone burst'
  standard - communicates to Ultratek CompactPulser over serial connection using pyserial using ascii commands
  tone burst - communicates to USBUT350 using MSL-LoadLib to access their 32 bit C SDK
'''
import os
import serial
import math
from msl.loadlib import Client64
import struct

class Pulser():
    '''
    Pulser connections are implemented as a class
    both types of pulsers will have the same function names, but they will behave differently depending on their type
    pulserType is required. kwargs will be the port name for 'standard' or the dll file location for 'tone burst'
    
    Programmable parameters include:
        * pulse voltage
        * pulse width
        * transducer mode: single or dual
        * trigger mode: external or internal at different PRF
        * damping resistors
        * gain
        * low and high pass filters
        * pulse repetition rate
        * high voltage switcher shut down time
    '''
    def __init__(self, pulserType, **kwargs):
        self.type = pulserType # Inform the pulserType
        # Allowed command values for the CompactPulser. Ranges include both end points.
        # TODO: update limits for tone burst
        self.voltageLimits = range(40, 351) # V
        self.pulseWidthLimits = range(20, 485) # ns
        self.dampingResistanceOptions = [8.4, 8.5, 9.9, 10, 48, 52, 375, 750] # ohms, selected by index
        self.prfLimits = range(10, 5001, 10) # Hz
        self.quietTimeLimits = range(2, 1000) # us
        self.gainLimits = range(-120, 841) # 10th of dB
        self.highPassFilterOptions = range(4) # corresponding to 0.6, 0.8, 1.8, 4.8 MHz
        self.lowPassFilterOptions = range(8) # corresponding to 5.9, 6.7, 7.5, 8.8, 18, 28, 48, All MHz
        self.transducerModeOptions = range(2) # 0 = single element, 1 = dual element
        
        # Initialize connection to the pulser based on the type
        self.connection = self.openPulser(pulserType, kwargs)

    def openPulser(self, pulserType, kwargs):
        '''
        creates the connection object based on the pulserType, either a pyserial instance or a win64 server

        Parameters
        ----------
        pulserType: ['standard', 'tone burst']
            'standard': Create a pyserial connection object. Note pyserial defaults match the ultratek connection parameters
                For reference these are:
                baudrate, bytesize, parity, stopbits, xonxoff = (9600, EIGHTBITS, PARITY_NONE, STOPBITS_ONE, False)
            'tone burst':
                Create an instance of the win64 client for interacting with the 32-bit dll
        '''

        if pulserType == 'standard':
            try: pulserSerial = serial.Serial(kwargs['pulserPort'])
            except serial.SerialException as error:
                print(f"Error opening pulser: {error}")
                return -1
            else: 
                return pulserSerial
        elif pulserType == 'tone burst':
            return usbut350Client(kwargs['dllFile'])
        else:
            print("pulserType not recognized. Make sure to set pulserType to either 'standard' or 'tone burst'")
            return -1

    def writeToPulser(self, command): # TODO: add verification that message is received        

        '''
        Function to send commands to the standard pulser by serial. Useful for turning things on/off or adjusting parameters
        Inputs: string command to send
        Function adds a carriage return to the command, encodes it to ascii, then sends to the pulser
        '''
        
        if self.type == 'standard':
            commandString = command + '\r'
            try:
                self.connection.write(commandString.encode('ascii'))
            except serial.SerialException as error:
                print(f"Error writing command to pulser: {error}")
                return -1
            else: return 0
        else:
            print("writeToPulser: pulserType is not Standard, serial commands not sent")
            return -1

    def setFrequency(self, freq, optimize=False):
        '''
        Change the frequency of the pulser
        Inputs a frequency in MHz        
        '''
        if self.type == 'standard':
            pulseWidth = self.optimizePulseWidth(freq, optimize)
            self.setPulseWidth(pulseWidth)

        elif self.type == "tone burst":
            # convert frequency to kHz
            # math.floor is used to round to nearest integer
            freqkhz = math.floor(freq * 1000)
            # send command
            self.connection.setFrequency(freqkhz)

    def setHalfCycles(self, halfCycles : int):
        if self.type == 'standard':
            # standard pulser does not have this attribute. Print warning message and continue
            print("pulser.setHalfCycles: pulserType 'standard' does not have attribute 'halfCycles'. Ignoring command.")

        elif self.type == 'tone burst':
            if 1 <= halfCycles and halfCycles <= 32:
                self.connection.setHalfCycles(halfCycles)
            else:
                print("pulser.setHalfCycles: parameter 'halfCycles' must be an integer between 1 and 32")
    
    def pulserOn(self, PRF=500):
        '''    
        Turns the pulser on at maximum pulse repetition frequency (PRF)
        Returns None
        '''
        self.setPRF(PRF)

    def pulserOff(self):
        '''    
        Turns off pulser by setting pulse repetition frequency to 0
        Returns None
        '''
        self.setPRF(0)

    def closePulser(self):
        '''
        Closes connection to pulser
        '''
        if self.type == 'standard':
            try: self.connection.close()
            except serial.SerialException as error:
                print(f"Error closing pulser connection: {error}")
                return -1
            else: return 0
        elif self.type == 'tone burst':
            return self.connection.shutdown_server32()

    def printPulserInfo(self):
        '''
        Prints the pulser type and connection information
        '''
        print(f"Pulser type: {self.type}")
        if self.type == 'standard':
            print(f"Pulser port: {self.connection.port}")
            print(f"Pulser baudrate: {self.connection.baudrate}")
            print(f"Pulser bytesize: {self.connection.bytesize}")
            print(f"Pulser parity: {self.connection.parity}")
            print(f"Pulser stopbits: {self.connection.stopbits}")
            print(f"Pulser xonxoff: {self.connection.xonxoff}") 
        elif self.type == 'tone burst': pass
        
        
    ##### serial read/write helpers ########
    def readResponse(self):
        '''Read one reply from the pulser (terminated by a carriage return) and return it as a stripped string.'''
        return self.connection.read_until(b'\r').decode('ascii').strip()

    def query(self, command):
        '''Send a query command such as 'G?' and return the pulser's reply.'''
        self.writeToPulser(command)
        return self.readResponse()

    def readSetting(self, code):
        '''
        Read an integer setting from the pulser.
        Sends f'{code}?' and expects a reply of the form f'{code}=<integer>'.
        Returns 0 if the reply is not in that form.
        '''
        response = self.query(f'{code}?')
        prefix = f'{code}='
        if response.startswith(prefix): return int(response[len(prefix):].strip())
        return 0

    def writeSetting(self, code, value, allowed, name):
        '''
        Check that value is in allowed, then send f'{code}{value}' to the pulser.
        Raises ValueError (naming the setting with name) if the value is not allowed.
        '''
        if value not in allowed:
            raise ValueError(f"pulser: {name} must be between {allowed[0]} and {allowed[-1]}, got {value}")
        return self.writeToPulser(f'{code}{value}')


    ##### setting/ getting parameters, section 3 of manual######## TODO: test all
    def saveDefaults(self):
        '''The command tells CompactPulser to save the current parameters as default parameters after the device BOOTS up'''
        self.writeToPulser('B')


    def setDampingResistor(self, d):
        '''There are 8 selections for damping resistors. They are: (8.4, 8.5, 9.9, 10, 48, 52, 375, 750) ohm
        The damping resistor is normally set to 750 ohms. Use the low value damping for the high frequency transducers.
        Parameters:
        -----------
        d: int to set to the selection in list
        '''
        self.writeSetting('D', d, range(len(self.dampingResistanceOptions)), 'damping resistor selection')

    def readDampingResistor(self, mode='settings'): # TODO: check
        '''mode 'settings' returns the selection index, 'values' returns the resistance in ohms'''
        value = self.readSetting('D')
        if mode == 'settings': return value
        elif mode == 'values': return self.dampingResistanceOptions[value]
        else: raise ValueError("mode must be 'settings' or 'values'")


    def setGain(self, gainValue : int):
        '''5.3
        G-ddd, Gddd. Set receiver gain in 10th of dB.
        To set 34.9 dB, use G349. The range is -12 dB to 84 dB (-120 to 840).
        '''
        self.writeSetting('G', gainValue, self.gainLimits, 'gain')

    def readGain(self):
        '''Returns gain in 10th of dB'''
        return self.readSetting('G')


    def setPassband(self, passband=[0,0]):
        ''' 5.4, 5.5
        passband: [H,L], where H and L are ints, the index of the MHz values:
        H: (0.6, 0.8, 1.8, 4.8)
        L: (5.9, 6.7, 7.5, 8.8, 18, 28, 48, All)
        '''
        high, low = passband
        # check both before sending either, so an invalid passband changes nothing
        if high not in self.highPassFilterOptions or low not in self.lowPassFilterOptions:
            raise ValueError(f"pulser: passband must be [H, L] with H from 0 to 3 and L from 0 to 7, got {passband}")
        self.writeSetting('H', high, self.highPassFilterOptions, 'high pass filter')
        self.writeSetting('L', low, self.lowPassFilterOptions, 'low pass filter')

    def readPassband(self, mode='settings'):
        '''mode can be 'settings' ([H, L] indices) or 'values' ([H, L] in MHz; L may be 'All')'''
        passband = [self.readSetting('H'), self.readSetting('L')]
        if mode == 'settings': return passband

        elif mode == 'values':
            values = []
            for code, index in zip('hl', passband):
                response = self.query(f'{code}{index}?') # reply looks like 'h0=0.6MHz'
                if response.startswith(code):
                    value = response[3:].rstrip('MHz').strip()
                    try: values.append(float(value))
                    except ValueError: values.append(value) # low pass option 7 is 'All'
            return values

        else: raise ValueError("mode must be 'settings' or 'values'")


    def setTransducerMode(self, d):
        ''' 5.6
        Md: Set transducer mode. 0=single element. 1=dual element
        '''
        self.writeSetting('M', d, self.transducerModeOptions, 'transducer mode')

    def readTransducerMode(self): # TODO: check
        return self.readSetting('M')


    def setPRF(self, PRF=0): # TODO: checks for when this is too low or too high
        '''
        Compact PUlser max PRF is 5000 Hz. P# command sets PRF to 10 * #, so P500 = 5000 Hz
        Parameters:
        --------------
        PRF: int, 10 to 5000
        '''
        if self.type == 'standard': # TODO: write test
            if PRF % 10 != 0: raise ValueError("PRF must be a multiple of 10")
            self.writeToPulser(f'P{PRF}')

        # Tone burst max PRF is 1000 Hz TODO: check available options
        elif self.type == 'tone burst': self.connection.setPRF(PRF)

    def readPRF(self): # TODO: check
        '''
        Returns prf in Hz
        '''
        return self.readSetting('P') * 10


    def setQuietTime(self, ddd):
        '''5.8
        Qddd Set quiet time in microsecond. 2 to 999 microseconds
        Ex: Q10 to set 10 us.
        '''
        self.writeSetting('Q', ddd, self.quietTimeLimits, 'quiet time (us)')

    def readQuietTime(self): # TODO: where is this useful?
        return self.readSetting('Q')


    def setVoltage(self, voltageValue : int):
        '''3.1'''
        self.writeSetting('V', voltageValue, self.voltageLimits, 'voltage (V)')

    def readVoltage(self):
        return self.readSetting('V')


    def optimizePulseWidth(self, freq, optimize=False):
        '''3.2'''
        # TODO: look at manual. 3.2 Pulse Width. Optimize at beginning: sweep within 25% of transducer f/2. Use normalized fft (/PW) wih highest peak and record/return pulse width and frequency. 
        # Pulse width ranges from 20 ns to 484 ns. The optimal pulse width is about half cycle of the transducer frequency. The following formula shows how to calculate the pulse width: 
        # Pulse width (ns) = 500 ÷ Ft where Ft is the frequency of the transducer in MHz.
        # For example: if the transducer frequency is 5 MHz, the pulse width is 500/5=100 ns. The calculated value is a start point. You need to change the value higher or lower in order to find the maximum response of the transducer. 
        pulseWidth = math.floor(500 / freq)
        if not optimize: return pulseWidth # TODO: implement as sweep and single PRF. transfer over serial connection?

    def setPulseWidth(self, pulseWidth):
        if self.type == 'standard':
            self.writeSetting('W', pulseWidth, self.pulseWidthLimits, 'pulse width (ns)')

    def readPulseWidth(self):
        '''
        Returns width in ns
        '''
        return self.readSetting('W')


# Set up class for calling tone burst functions using msl-loadlib 64 bit client LATER
class usbut350Client(Client64):
    """Call a function in 'my_lib.dll' via the 'MyServer' wrapper."""

    def __init__(self, dllLocation):
        # Specify the name of the Python module to execute on the 32-bit server (i.e., 'my_server')
        # append_sys_path lets the 32-bit server find usbut350Server.py, which lives next to this file
        super(usbut350Client, self).__init__(module32='usbut350Server', dllFile = dllLocation,
                                             append_sys_path=os.path.dirname(os.path.abspath(__file__)))

    def initialize(self, port = 0):
        return self.request32('initialize', port)

    def findPort(self):
        return self.request32('findPort')

    def setPRF(self, freq):
        return self.request32('setPRF', freq)

    def pulserOn(self):
        return self.request32('pulserOn')

    def pulserOff(self):
        return self.request32('pulserOff')

    def setFrequency(self, freq = 2250, polarity = 0):
        return self.request32('setFrequency', freq, polarity)

    def setHalfCycles(self, halfCycles = 16):
        return self.request32('setHalfCycles', halfCycles)

    # incomplete version, just sets to max voltage
    # TODO: implement actual selection
    def setVoltage(self):
        return self.request32('setVoltage')



# pulser = Pulser('standard', pulserPort='COM15')
# pulser.setPassband([0,7])
# print(pulser.readPassband(mode='values'))
