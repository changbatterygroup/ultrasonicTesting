# assume pip install ultrasonicTesting has been run

from ultrasonicTesting.runExperiment import runExperiment
from ultrasonicTesting.parameters import setParameters

experimentParams = setParameters()
runExperiment(experimentParams)
