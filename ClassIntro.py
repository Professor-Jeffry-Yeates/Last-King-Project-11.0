__version__="11.0.0"
import multiprocessing, sys
multiprocessing.freeze_support()

# Setup GUI and imports
from ScenarioMapClass import *
from ScenarioClass import ScenarioClass
from EndingSceneClass import EndingSceneClass
from StudentInfoClass import StudentInfoClass
from DungeonMapClass import DungeonMapClass
from SetupGameClass import SetupGameClass

gameSetup = SetupGameClass("Quiz_Content", debugging=False, shortcut=True, showPath=False)
(canvas, data) = gameSetup.primaryValues()

# Scene 1 is player name input
class sceneOne():
    def __init__(self, canvas, data, returnFunction):
        size = data.getResource("size")
        scene = StudentInfoClass(canvas, data, *size["enterStudent"], 
                                 returnFunction=returnFunction )

# Scene 2 is the scenario map and instructions
class sceneTwo():
    def __init__(self, canvas, data, returnFunction):
        size = data.getResource("size")
        scene = ScenarioMapClass(canvas, data, *size("scenarioMap"),
                scenarioInstructions=size("scenarioInstructions"),
                miniCompassCoordinates=size("miniCompass"), 
                returnFunction=returnFunction )

# Part 3 is the dungeon map
class sceneThree():
    def __init__(self, canvas, data, returnFunction):
        size = data.getResource("size")
        scene = DungeonMapClass(canvas, data, *size("scenarioMap"),
                scenarioInstructions=size("scenarioInstructions"), 
                returnFunction=returnFunction, showPath=True )


# Part 4 is the ending scene back at home
class sceneFour():
    def __init__(self, canvas, data, returnFunction):
        size = data.getResource("size")
        scene = EndingSceneClass(canvas, data, *size("scenarioMap"), 
                finalMessage=size["enterStudent"],
                scenarioInstructions=size("scenarioInstructions"), 
                returnFunction=returnFunction, showPath=gameSetup.showPath )
        
# Define & start the scenarios
scenarioFour = ScenarioClass(sceneFour)
scenarioThree = ScenarioClass(sceneThree, nextScenario=scenarioFour)
scenarioTwo = ScenarioClass(sceneTwo, nextScenario=scenarioThree)
scenarioOne = ScenarioClass(sceneOne, nextScenario=scenarioTwo)

scenarioOne.startScene(canvas, data)
canvas.mainloop() 
