import sys
sys.path.append('../src')

from src.ultrasonicTesting.parameters import setParameters
from src.ultrasonicTesting.runExperiment import runExperiment

import numpy as np

def shuffled_arange():
    arr = np.arange(-50,50,5)
    np.random.shuffle(arr)
    return arr

# collectionMode = 'transmission'
# waves = 1000
# samples = 20000
# measureDelay = 4

collectionMode = 'echo'
waves = 1000
samples = 15000
measureDelay = 3
autoRangeTrans = 0

experimentParams = setParameters(
    gui=False,
    experiment='single pulse',

    axis='z',
    distance=-20,

    transducerFrequency=2.25,
    collectionMode=collectionMode,
    pulserType='standard',
    measureTime=30,
    measureDelay=measureDelay,
    voltageRange=2,
    autoRangeTrans=autoRangeTrans,
    autoRangeEcho=autoRangeTrans,
    waves=waves,
    samples=samples,
    halfCycles=2,

    multiplexer=False,
    collectionDirection='forward',
    voltageOffsetForward=0.0,
    voltageOffsetReverse=0.0,
    gainForward=500,
    gainReverse=500,
    picoModule=1,
    pulseModule=0,
    rfSwitch=2,
    t0PulseSwitch=3,
    t0ReceiveSwitch=3,
    t1PulseSwitch=0,
    t1ReceiveSwitch=0,

    experimentFolder='C://Users//changlab//Desktop//UT Data//TMM_SS_characterization//',
    experimentName='tall_rods_steel_steel_top',
    experimentBaseName='test_multiscan_data',
    saveFormat='sqlite',
    postAnalysis=False,

    primaryAxis='X',
    secondaryAxis='Z',
    primaryAxisRange=150,
    primaryAxisStep=1,
    secondaryAxisRange=25,
    secondaryAxisStep=-1,

    scanInterval=1,
    numberOfScans=1,
    pulseInterval=1,
    experimentTime=10,

    pulserPort='COM15',
    scannerPort='COM6',
    dllFile='C://USUTSDK//USBUTSDKC//USBUT.dll',
    multiplexerPort='COM19',

    transducerHolderHeight=30,
    scannerMaxDimensions=(220, 220, 240),
)

runExperiment(experimentParams)
