import sys, os
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from CoffeeBean import * # LabelFrame, Label, Frame
from CoffeeCanvas import * #CanvasButton, SimpleCanvas, SmartOval, GifLabel, GifImage
    
gifFacing = None

def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    canvas = SimpleCanvas("Text GifLabel", height=500, width=500)
    
    path = Path.cwd()
    file = "Torch_burning.gif" #"Torch_burning.gif"
    torchPath = Path.joinpath(path, file)
    if not torchPath.is_file():
        messagebox.showerror("GIF Player", f"File not found:\n{torchPath}", parent=canvas.window.root)
        canvas.quit()
        return 1
    torchPath = os.getcwd() + "\\" + file
    title = "Badges"
    standardFont = ("TKDefaultFont", 14)

    # Get the positioning of the question area
    x,y,width,height = 10,10,480,480

    # Frame contents
    frameHeight = 70
    badgesFormat = dict( sticky="full", relief=tk.SOLID, borderwidth=2, 
                              font=(standardFont[0], standardFont[1], 'bold italic'), columnweights=1 )
    badgesFrame = LabelFrame( canvas, badgesFormat, text=title, x=x, y=y, 
                                    width=width, height=frameHeight) 

    frameFormat = dict( sticky="full", borderwidth=0 )#, relief=tk.SOLID)
    iconFrame = Frame( badgesFrame, frameFormat, columnweights=4, rowweights=1)

    positioningObject = Label( badgesFrame, text="", coord=(0,0), 
                                           font=standardFont, background="Pink", sticky=tk.NSEW)
                                                  
    torchLabel = GifLabel( badgesFrame, text=f"{50} X ", image=torchPath, 
                                coord=(0,1), font=standardFont, 
                                compound=tk.RIGHT, sticky=tk.NSEW)
                                              
    torchIcon = GifImage( canvas, 300,300, path=torchPath)
    ###################################################################
    def moveTo100Degrees(self, *args):
        torchIcon.rotateGifToDegree(100.0)

    CanvasButton( canvas, (20,350), (110,380), text="Target 100", shape=SmartOval,
                                  pushButton="Red", pushText="Black", action=moveTo100Degrees)
    
    CanvasButton( canvas, (20,400), (80,430), text="Stop", shape=SmartOval,
                                  pushButton="Red", pushText="Black", action=torchIcon.GifStopAtSequenceEnd)

    CanvasButton( canvas, (120,400), (180,430), text="Start", shape=SmartOval,
                                  pushButton="Red", pushText="Black", action=torchIcon.GifStart)

    CanvasButton( canvas, (220,400), (280,430), text="Pause", shape=SmartOval,
                                  pushButton="Red", pushText="Black", action=torchIcon.GifPause)

    CanvasButton( canvas, (320,400), (380,430), text="Resume", shape=SmartOval,
                                  pushButton="Red", pushText="Black", action=torchIcon.GifResume)

    CanvasButton( canvas, (420,400), (480,430), text="Hide", shape=SmartOval,
                                  pushButton="Red", pushText="Black", action=torchIcon.GifHide)

    CanvasButton( canvas, (20,440), (80,470), text="Unhide", shape=SmartOval,
                                  pushButton="Red", pushText="Black", action=torchIcon.GifUnhide)

    CanvasButton( canvas, (120,440), (180,470), text="Show", shape=SmartOval,
                                  pushButton="Red", pushText="Black", action=torchIcon.GifShowSequence)

    def holdFive(self,*args):
        torchIcon.GifShowSequence(5)
    
    CanvasButton( canvas, (220,440), (280,470), text="Show 5", shape=SmartOval,
                                  pushButton="Red", pushText="Black", action=holdFive)

    CanvasButton( canvas, (320,440), (380,470), text="Rotate+", shape=SmartOval,
                                  pushButton="Red", pushText="Black", action=torchIcon.GifRotatePlus)

    CanvasButton( canvas, (420,440), (480,470), text="Rotate-", shape=SmartOval,
                                  pushButton="Red", pushText="Black", action=torchIcon.GifRotateMinus)

    def anyGifKeyRelease(self, *args):
        global gifFacing
        torchIcon.GifStopAndReset()
        gifFacing = None

    def gifKeyMovement(self, direction, degree, x, y):
        global gifFacing
        if gifFacing != direction:
            torchIcon.rotateGifToDegree(degree)
            gifFacing = direction
            torchIcon.GifResume()
        torchIcon.move(x,y)

    def gifMoveUp(self,*args):
        gifKeyMovement(self, "Up", 0.0, 0, -1)
    def gifMoveDown(self,*args):
        gifKeyMovement(self, "Down", 180.0, 0, 1)
    def gifMoveLeft(self,*args):
        gifKeyMovement(self, "Left", 90.0, -1, 0)
    def gifMoveRight(self,*args):
        gifKeyMovement(self, "Right", 270.0, 1, 0)

    def gifMoveUpLeft(self,*args):
        gifKeyMovement(self, "UpLeft", 45.0, -1, -1)
    def gifMoveDownLeft(self,*args):
        gifKeyMovement(self, "DownLeft", 135.0, -1, 1)
    def gifMoveUpRight(self,*args):
        gifKeyMovement(self, "UpRight", 315.0, 1, -1)
    def gifMoveDownRight(self,*args):
        gifKeyMovement(self, "DownRight", 225.0, 1, 1)

    canvas.keyContinuousUntilReleaseFunctions("Up",gifMoveUp, anyGifKeyRelease)
    canvas.keyContinuousUntilReleaseFunctions("Down",gifMoveDown, anyGifKeyRelease)
    canvas.keyContinuousUntilReleaseFunctions("Left",gifMoveLeft, anyGifKeyRelease)
    canvas.keyContinuousUntilReleaseFunctions("Right",gifMoveRight, anyGifKeyRelease)

    canvas.keyContinuousUntilReleaseFunctions("q",gifMoveUpLeft, anyGifKeyRelease)
    canvas.keyContinuousUntilReleaseFunctions("s",gifMoveDownRight, anyGifKeyRelease)
    canvas.keyContinuousUntilReleaseFunctions("a",gifMoveDownLeft, anyGifKeyRelease)
    canvas.keyContinuousUntilReleaseFunctions("w",gifMoveUpRight, anyGifKeyRelease)

    canvas.window.root.deiconify()
    canvas.mainloop()
    return 0

def doNothing(*args):
    return

if __name__ == "__main__":
    raise SystemExit(main())