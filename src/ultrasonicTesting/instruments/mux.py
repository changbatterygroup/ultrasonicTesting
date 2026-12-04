import serial
# TODO: One signal is noticably different from the other. Probably. becuase the signals arent both going through pulser

class Mux():
    '''
    class for controlling Cytec CXAR multiplexer
    establish connection to port, gather data from import params, perform basic error checking
    requires the experimentParams dict to run
    '''
    def __init__(self, params):
        '''create serial connection object for mux. Envison grid:
        '''
        try: self.connection = serial.Serial(params['multiplexerPort'])
        except serial.SerialException as error:
            print(f"Error opening multiplexer: {error}")
            return -1

        # convert input module and switch definitions to (module, switch) addresses
        self.TX_module = params['TX_module']
        self.RX_module = params['RX_module']
        self.t0_switch = params['t0_switch']
        self.t1_switch = params['t1_switch']
        # Is there slowdown if there are too many commands?
        # switch mux soon as pulse is over --> input of self.pulser.pulseWidth, or read...

        # define mode/direction combinations in terms of switches that are on
        self.transForward = [(self.TX_module, self.t0_switch), (self.RX_module, self.t1_switch)] 
        self.transReverse = [(self.TX_module, self.t1_switch), (self.RX_module, self.t0_switch)]
        self.echoForward = [(self.TX_module, self.t0_switch)] 
        self.echoReverse = [(self.TX_module, self.t1_switch)]

        # ensure there are no dangerous or poorly formed address combinations in the input
        self.errorCheckAddresses(params)

        # set the multiplexer to answerback mode to ensure all commands are received
        self.writeToMux('A 1 73')

    def closeMux(self):
        '''
        close all switches and close serial connection
        '''        
        self.clearMux()
        try: self.connection.close()
        except serial.SerialException as error:
            print(f"Error closing multiplexer connection: {error}")
            return -1
        return 0

    def writeToMux(self, command: str):
        '''
        Inputs a command string
        Appends an `\r`, encodes the string and passes it to the multiplexer
        Reads response and ensures no error codes were given (that is, response==0 or 1)
        Raises an error and closes all switches if an error code occurs        
        '''
        # print('command:', command, 'utf-8:', (command + '\r').encode('utf-8'))
        self.connection.write((command + '\r').encode('utf-8'))
        response = self.connection.read_until('\r'.encode('utf-8'))
        clean_response = response.replace(b'\x00', b'').strip()
        response = int(clean_response.decode('utf-8', errors='ignore'))
        if response != 0 and response != 1:
            self.clearMux()
            raise MuxError("Multiplexer returned the error code '" + str(response) + "'. Experiment aborted. "
                                                            "See https://cytec-ate.com/quickstart/remote/ for documentation")
        else: return 0

    def clearMux(self):
        '''
        runs the 'C' command, which turns off all switches
        '''
        self.writeToMux('C')
        return 0

    def openSwitch(self, switch):
        '''
        runs the 'L# # #' command, which opens the specified switch
        inputs a switch address tuple        
        '''
        
        if None in switch:
            raise MuxError("An address containing None was passed to openSwitch. This is not a valid address. Experiment aborted.\n"
                           "If this error appears during normal operation, please send your experimental parameters to Sam. Congratulations! You have found"
                           " an interesting edge case to the guardrails.")
        # convert switch address to command string
        commandString = "L0 " + str(switch[0]) + " " + str(switch[1])
        self.writeToMux(commandString)
        return 0

    def closeSwitch(self, switch):
        '''
        runs the 'U# # #' command, which closes the specified switch
        inputs a switch address tuple        
        '''
        
        if None in switch:
            raise MuxError("An address containing None was passed to closeSwitch. This is not a valid address. Experiment aborted.\n"
                           "If this error appears during normal operation, please send your experimental parameters to Sam. Congratulations! You have found"
                           " an interesting edge case to the guardrails.")
        # convert switch address to command string
        commandString = "U0 " + str(switch[0]) + " " + str(switch[1])
        self.writeToMux(commandString)
        return 0


    def openSwitches(self, switches):
        '''
        opens a list of switches in successions
        inputs a list of switch address tuples
        performs error checking on the list, ensuring that the pulse and receive addresses of the same transducer are not
          input at the same time (this directly connects the pulser to picoscope and will break the picoscope)
          If an unsafe combination is input, closes all switches and raises an error
        then it runs openSwitch for each input switch        
        '''
        
        # check for unsafe switch combinations
        t0Pulsing = False
        t0Receiving = False
        t1Pulsing = False
        t1Receiving = False
        
        for switch in switches:
            if switch[0]!=switch[1] and switch[1]==switch[1]:
                self.clearMux()
                raise MuxError("Unsafe combination of switch openings detected. Experiment aborthed. Ensure no direct connection between open switches between module 1 and 0")

            # No unsafe combinations detected so open the switches
            else: self.openSwitch(switch)
        return 0

    def setMuxConfiguration(self, mode : str, direction : str):
        '''
        Changes the state of the multplexer to match the given collection mode (transmission or pulse-echo) and direction (forward or reverse)
        First clearMuxs the prior state, then opens all of the requested switches
        Inputs the mode and direction strings, returns 0 when operation is complete
        '''
        self.clearMux()
        if mode=='transmission' and direction=='forward':
            self.openSwitches(self.transForward)
        elif mode=='transmission' and direction=='reverse':
            self.openSwitches(self.transReverse)
        elif mode=='echo' and direction=='forward':
            self.openSwitches(self.echoForward)
        elif mode=='echo' and direction=='reverse':
            self.openSwitches(self.echoReverse)
        else:
            print("Mux.setMuxConfiguration: Invalid mode/direction input. Only valid values are mode = 'transmission' or 'echo' "
                  "and direction = 'forward' or 'reverse'.\nInputs were mode = " + mode + " and direction = " + direction + "\nAction was aborted.")
            return -1
        return 0

    def errorCheckAddresses(self, params):
        '''
        helper function to check that input mux addresses will not cause errors
        Raises an exception if the picoscope and pulser tx channel are on the same module
        or if the experiment specified in params requires a component that has a (None, None) address
        '''
        
        # TODO: figure this out
        # check that requested collectionMode and collectionDirection do not require a None address
        # can't think of a clever way to do it so we'll brute force it. It only needs to be done once per experiment so optimization isn't critical
        addressList = []
        mode = params['collectionMode']
        dir = params['collectionDirection']
        if (mode=='transmission' or mode=='both'):
            if (dir=='forward' or dir=='both'):
                addressList = addressList + self.transForward
            if (dir=='reverse' or dir=='both'):
                addressList = addressList + self.transReverse
        if (mode=='pulse-echo' or mode=='both'):
            if (dir=='forward' or dir=='both'):
                addressList = addressList + self.echoForward
            if (dir=='reverse' or dir=='both'):
                addressList = addressList + self.echoReverse

        # check for duplicate addresses
        # TODO: maybe delete this test? there should be duplicates in address list, so check this another way
        addressSet = set(addressList)
        if len(addressSet) != len(addressList):
            raise MuxError("The input list of addresses contains duplicates. Please ensure no two addresses share the same "
                           "(module, switch) numbers and try again.\n"
                           "If you are getting this error but there are no duplicate numbers, check that the addresses with (None, None) match the input experiment mode and direction.")

        # iterate through the addressList and raise an error if any of them are improperly formed or None
        for addr in addressList:
            if None in addr:
                raise MuxError("The specified collectionMode and collectionDirection require a multiplexer address that contains a None value."
                               "Ensure that all required channels are plugged in and that the input addresses are correct and try again.")
            if len(addr) != 2:
                raise MuxError("An input address " + str(addr) + " has the incorrect length. Multiplexer addresses must be tuples of length 2.")
            for num in addr:
                if type(num) != int:
                    raise MuxError("An input address " + str(addr) + " is improperly formatted. All characters in an address must be integers or None.")
        return 0

# Create error class for issues relating to multiplexer configuration and operation
class MuxError(Exception):
    pass