from .acquisition import ultrasonicScan as scan
from .acquisition import multiscan
from .acquisition import setupFunctions as setup
from .acquisition import repeatPulse
from .gui import gui

# Function to choose experiment function based on parameters
def runExperiment(params: dict): 
    if params['gui']:
        gui.startGUI(params)

    else:
        experiment = params['experiment'] # get the experiment from the input
        match experiment: # run the appropriate experiment function
            
            case 'move': # 'move' = move the transducers
                setup.moveScanner(params) # no edits
                
            case 'single pulse': # 'single pulse' = perform a single test pulse
                setup.singlePulseMeasure(params) # TODO: checking

            case 'repeat pulse': # 'repeat pulse' = perform repeated test pulses
                repeatPulse.repeatPulse(params)# TODO: check

            case 'sweep': # 'sweep' = sweep over a set of experiment parameters #TODO: in all cases, try setup so we can run through all checks. print ('all vhevks passed') then run exp
                repeatPulse.sweepParameters(params, params['sweepParams'])# TODO: check

            case 'single scan': # 'single scan' = perform a single 2D scan
                scan.runScan(params)# TODO: check

            case 'multi scan': # 'multi scan' = repeat a 2D scan with a set frequency
                multiscan.multiscan(params)# TODO: check

           
            case _: # Match case where no matching experiment is input
                print("No experiment matches input. Check the value of the 'experiment' parameter and ensure it is a valid experiment")
                print("Valid experiments are: 'move', 'single pulse', 'sweep', 'single scan', and 'multi scan'")

