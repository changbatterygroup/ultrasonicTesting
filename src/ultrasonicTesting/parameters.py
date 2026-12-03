
# TODO: Do we wanna keep the docstring and use **kwargs? This is what matplotlib and many other pkgs do to improve input parameter flexibility.
def setParameters(
    gui=False, experiment='single pulse',
    # moving
    axis='z', distance=-10,
    # pulser settings
    transducerFrequency=2.25, collectionMode='echo', pulserType='standard',
    pulserVoltage=300, pulserPassband=[0,0], pulserPRF=500,
    # tone burst only
    halfCycles=2,
    # Picoscope settings
    measureTime=45, measureDelay=48, # TODO: check
    autoRangeTrans=False, autoRangeEcho=False,
    waves=1000, samples=1000,
    # multiplexer
    multiplexer=False,collectionDirection='both',
    voltageOffsetForward=0.0, voltageOffsetReverse=0.0,
    gainForward=500, gainReverse=500,
    TX_module=1, RX_module=0, t0_switch=3, t1_switch=0, 
    # TODO: was there any benefit to having different switches for the same transducer?
    # saving
    experimentFolder='C://Users//changlab//Desktop//UT Data//FT//',
    experimentName='101926_singrollwtape_scan_1mm_front_lowerhalfofprismatic',
    experimentBaseName='test_multiscan_data',
    saveFormat='sqlite', postAnalysis=False,
    # scan
    primaryAxis='X', primaryAxisRange=150, primaryAxisStep=1,
    secondaryAxis='Z', secondaryAxisRange=20, secondaryAxisStep=-1,
    # collection
    scanInterval=1, numberOfScans=1, pulseInterval=1, experimentTime=10,
    # sweep
    sweepParams={},
    # connections
    pulserPort='COM15', scannerPort='COM6', multiplexerPort='COM19',
    dllFile='C://USUTSDK//USBUTSDKC//USBUT.dll',
    # scan safety tests TODO: recheck
    transducerHolderHeight=30, scannerMaxDimensions=(220, 220, 240), # TODO: is there are way to get global position in gcode?
):
    '''Set and return all ultrasonic-experiment parameters.

     Configure and return the parameters for an ultrasonic experiment. Select an
     experiment type, provide the relevant settings, and run the script. In PyCharm,
     run it with Shift+F10 or the green play button. Set ``gui=True`` to use the
     graphical setup; otherwise, the supplied parameter values are used.

     :param gui: Use the graphical setup instead of the supplied values.
     :param experiment: Experiment type: ``move`` moves the transducers, ``single pulse`` takes one test pulse, ``repeat pulse`` collects pulses at one location, ``single scan`` performs one 2D scan, and ``multi scan`` repeats a 2D scan.
     :param axis: Axis to move for a ``move`` experiment.
     :param distance: Movement distance in mm for a ``move`` experiment.
     :param transducerFrequency: Transducer frequency in MHz. Ultrasonic settings apply to single-pulse, single-scan, and multi-scan experiments; current options are 2.25 and 50.
     :param collectionMode: Collection mode: ``transmission``, ``echo``, or ``both``. Ultrasonic settings apply to single-pulse, single-scan, and multi-scan experiments.
     :param pulserType: Pulser type: ``standard`` uses the CompactPulser, while ``tone burst`` uses the USBUT350.
     :param measureTime: Collection duration in microseconds.
     :param measureDelay: Trigger delay in microseconds.
     :param pulserVoltage: Pulser voltage, from 40 to 300 V.
     :param voltageRange: Picoscope voltage range in volts; accepts 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, or 20.
     :param pulserPassband: Pulser passband as ``[H, L]``. H values 0-3 correspond to 0.6, 0.8, 1.8, and 4.8 MHz; L values 0-7 correspond to 5.9, 6.7, 7.5, 8.8, 18, 28, 48, and All.
     :param autoRangeTrans: Rerun measurements when the signal range changes substantially, enabling a tighter Picoscope range at the cost of potentially 2-3 times more collection overhead. For transmission measurements it changes the voltage range.
     :param autoRangeEcho: Calculate and adjust the echo offset and gain automatically; this may increase measurement time.
     :param waves: Number of averaged waves.
     :param samples: Number of data points per wave.
     :param halfCycles: Tone-burst pulsing half-cycles, from 1 through 32; applies only to tone-burst pulsing.
     :param multiplexer: Enable multiplexer operation. When false, the assumed wiring places the trigger on Channel B and RF/receiver data on Channel A.
     :param collectionDirection: Multiplexer direction: ``forward``, ``reverse``, or ``both``. Forward pulses use Channel A and reverse pulses use Channel B.
     :param voltageOffsetForward: Forward-direction voltage offset used to compensate for pulse-echo baselines.
     :param voltageOffsetReverse: Reverse-direction voltage offset used to compensate for pulse-echo baselines.
     :param gainForward: Forward-direction pulser gain used for pulse-echo measurements.
     :param gainReverse: Reverse-direction pulser gain used for pulse-echo measurements.
     :param picoModule: Multiplexer C-port row connected to Picoscope Channel A. Receive/RF channels belong to this row.
     :param pulseModule: Multiplexer row connected to the pulser TX output. Pulsing channels belong to this row.
     :param rfSwitch: Multiplexer switch column for the RF/receiver channel.
     :param t0PulseSwitch: Multiplexer switch column for the T0 pulse channel.
     :param t0ReceiveSwitch: Multiplexer switch column for the T0 receive channel.
     :param t1PulseSwitch: Multiplexer switch column for the T1 pulse channel.
     :param t1ReceiveSwitch: Multiplexer switch column for the T1 receive channel.
     :param experimentFolder: Output folder for experiment files. Saving settings apply to single scans, multi scans, and repeat pulses.
     :param experimentName: Filename for single scans and repeat pulses; receive a ``.json`` or ``.sqlite3`` suffix according to ``saveFormat``.
     :param experimentBaseName: Base filename for multi-scan output.
     :param saveFormat: Output format: ``sqlite`` or ``json``. SQLite is recommended.
     :param postAnalysis: Enable supported post-analysis for single or multi scans saved as SQLite, including max-min, STA/LTA, Hilbert-envelope, plot, and CSV output.
     :param primaryAxis: Primary motion axis for a scan. X and Z are recommended for the primary and secondary axes.
     :param secondaryAxis: Secondary motion axis for a scan. X and Z are recommended for the primary and secondary axes.
     :param primaryAxisRange: Primary-axis scan range in mm.
     :param primaryAxisStep: Primary-axis scan step in mm.
     :param secondaryAxisRange: Secondary-axis scan range in mm.
     :param secondaryAxisStep: Secondary-axis scan step in mm.
     :param scanInterval: Minimum time in seconds between multi-scan starts.
     :param numberOfScans: Number of scans in a multi-scan experiment.
     :param pulseInterval: Minimum time in seconds between repeat-pulse collections.
     :param experimentTime: Total repeat-pulse collection time in seconds.
     :param sweepParams: Mapping of input names to lists of values to sweep. By default, it sweeps ``halfCycles`` over 0 through 32.
     :param pulserPort: USB/COM port for the pulser.
     :param scannerPort: USB/COM port for the scanner.
     :param dllFile: SDK DLL path, used only for tone-burst pulsing.
     :param multiplexerPort: USB/COM port for the multiplexer; used only when ``multiplexer=True``.
     :param transducerHolderHeight: Transducer-holder Z-length in mm.
     :param scannerMaxDimensions: Scanner maximum build volume as (X, Y, Z) in mm.
     :returns: A dictionary containing the experiment settings.
    '''
    return {
        'gui': gui,
        'experiment': experiment,
        'axis': axis,
        'distance': distance,
        'transducerFrequency': transducerFrequency,
        'collectionMode': collectionMode,
        'pulserType': pulserType,
        'measureTime': measureTime,
        'measureDelay': measureDelay,
        'pulserVoltage': pulserVoltage,
        # 'voltageRange': voltageRange,
        'pulserPassband': pulserPassband,
        'autoRangeTrans': autoRangeTrans,
        'autoRangeEcho': autoRangeEcho,
        'waves': waves,
        'samples': samples,
        'halfCycles': halfCycles,
        'multiplexer': multiplexer,
        'collectionDirection': collectionDirection,
        'voltageOffsetForward': voltageOffsetForward,
        'voltageOffsetReverse': voltageOffsetReverse,
        'gainForward': gainForward,
        'gainReverse': gainReverse,
        'TX_module': TX_module,
        'RX_module': RX_module,
        't0_switch': t0_switch,
        't1_switch': t1_switch,
        'experimentFolder': experimentFolder,
        'experimentName': experimentName,
        'experimentBaseName': experimentBaseName,
        'saveFormat': saveFormat,
        'postAnalysis': postAnalysis,
        'primaryAxis': primaryAxis,
        'secondaryAxis': secondaryAxis,
        'primaryAxisRange': primaryAxisRange,
        'primaryAxisStep': primaryAxisStep,
        'secondaryAxisRange': secondaryAxisRange,
        'secondaryAxisStep': secondaryAxisStep,
        'scanInterval': scanInterval,
        'numberOfScans': numberOfScans,
        'pulseInterval': pulseInterval,
        'experimentTime': experimentTime,
        'sweepParams': sweepParams,
        'pulserPort': pulserPort,
        'scannerPort': scannerPort,
        'dllFile': dllFile,
        'multiplexerPort': multiplexerPort,
        'transducerHolderHeight': transducerHolderHeight,
        'scannerMaxDimensions': scannerMaxDimensions,
    }
