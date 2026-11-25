if __name__ == "__main__":
    
    import sys, os
    import tkinter as tk
    from pathlib import Path
    from tkinter import messagebox
    from CoffeeBean import * # LabelFrame, Label, Frame
    from CoffeeCanvas import * #CanvasButton, SimpleCanvas, SmartOval, GifLabel, GifImage


#draggingValue = dictionary.get('dragging', False)
        #dragging = draggingValue if isinstance(draggingValue, bool) else False
        #draggingSpecificallyAllowed = dragging
        #self.dragActive = dragging




        # Beyond True/False, if a dictionary is provided, it can contain additional information 
        # about the dragging behavior.  For example:
        #   boundries on where the object can or can't be dragged,
        #   leave a connecting line behind the object with specific line attributes,
        #   landing on named target(s) can trigger a function or leave a line connection
        #if isinstance(draggingValue, dict):
        #    pass


class DragInfoClass():
    def __init__(self, object, dictionary):
        self.object = object
        self.canvas = object.canvas
        self.dictionary = {}
        for key,value in dictionary.items():
            self.dictionary[key.lower()] = value

        self.widget = self.dictionary.get('widget', None)
        self.ghostImage = self.dictionary.get('ghosted',None)
        self.cage = self.dictionary.get('cage',[])
        self.restricted = self.dictionary.get('restricted',[])
        self.restrictions = len(self.restricted) > 0 or len(self.cage) > 0
        self.dragActivated = False
        
        def doNothing(self, *args, **kwargs): return
        self.targetFunction = doNothing
        self.missFunction = doNothing
        self.hitFunction = doNothing
        self.targetAcquiredFunction = doNothing
        
        self.target = self.dictionary.get('target',[])
        self.specials = len(self.target) > 0

        if 'targetfunction' in self.dictionary:
            self.targetFunction = self.dictionary['targetfunction']
            self.specials = True
        if 'missfunction' in self.dictionary:
            self.missFunction = self.dictionary['missfunction']
            self.specials = True
        if 'hitfunction' in self.dictionary: 
            self.hitFunction = self.dictionary['hitfunction']
            self.specials = True
        if 'targetacquiredfunction' in self.dictionary:
            self.hitFunction = self.dictionary['targetacquiredfunction']
            self.specials = True

        self.drag_start_x = 0
        self.drag_start_y = 0
        self.dragSetup()

    def dragStarted(self, event):
        self.dragChange = False
        self.drag_start_x = self.canvas.root.winfo_pointerx()
        self.drag_start_y = self.canvas.root.winfo_pointery()
        if ( ghost:= self.ghostImage):
            pass
        #print(f"Start moving by ({self.drag_start_x},{self.drag_start_y})")

    def drag(self, event):
        """drag object to mouse location"""
        if self.canvas:
            dx = event.x_root - self.drag_start_x
            dy = event.y_root - self.drag_start_y
            if dx != 0 or dy != 0:
                if self.restrictions:
                    pass
                self.dragChange = True

                # For combined objects, move all of them using the parent of this class
                self.object.move(dx,dy)
                self.drag_start_x = event.x_root
                self.drag_start_y = event.y_root
                self.canvas.widget.update_idletasks()
                #print(f"      Moving by ({dx},{dy})")

    def dragComplete(self, event):
        # If nothing moved, treat this as a selection
        if not self.dragChange:
            if self.object.selectable: 
                self.object.callActions() # Only call actions that are selectable actions
                #print(f"      Clicked at ({event.x_root},{event.y_root})")
            elif self.specials:
                pass
        #print(f"Stop moving at ({self.drag_start_x},{self.drag_start_y})")
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.dragChange = False

        # Print bounding box in ctrl key is held down
        if self.canvas.development:
            if event is not None:
                if hasattr(event, 'state') and type(event.state) == int:
                    if event.state & 0x0004: # 4 is click, +Control key is 8, +Shift is 12
                        print(self.object)

    def dragSetup(self):
        """Prepare the widget or canvas object to be dragged with the mouse"""
        if not self.dragActivated:
            if self.canvas.bindingAllowed:
                if self.widget is not None: # We are working with a widget, not a canvas item
                    self.dragActivated = True
                    self.widget.unbind('<Button-1>') # Unbind anything already bound to Button-1, like a selection
                    self.widget.bind('<B1-Motion>', self.drag)
                    self.widget.bind('<ButtonPress-1>', self.dragStarted)
                    self.widget.bind('<ButtonRelease-1>', self.dragComplete)
                elif self.object.id is not None:
                    self.dragActivated = True
                    self.canvas.widget.tag_unbind(self.object.id, '<Button-1>') # Unbind anything already bound to Button-1, like a selection
                    self.canvas.widget.tag_bind(self.object.id, '<B1-Motion>', self.drag)
                    self.canvas.widget.tag_bind(self.object.id, '<ButtonPress-1>', self.dragStarted)
                    self.canvas.widget.tag_bind(self.object.id, '<ButtonRelease-1>', self.dragComplete)

    def dragRelease(self):
        """Stop allowing the dragging of the object with the mouse"""
        if self.dragActivated:
            if self.widget is not None: # We are working with a widget, not a canvas item
                self.dragActivated = False
                self.widget.unbind('<B1-Motion>')
                self.widget.unbind('<ButtonPress-1>')
                self.widget.unbind('<ButtonRelease-1>')
            elif self.object.id is not None:
                self.dragActivated = False
                self.canvas.widget.tag_unbind(self.object.id, '<B1-Motion>')
                self.canvas.widget.tag_unbind(self.object.id, '<ButtonPress-1>')
                self.canvas.widget.tag_unbind(self.object.id, '<ButtonRelease-1>')

class ActionInterface():
    """ Interface / Mixin to add functionality to a class"""
    def __init__(self, canvas, dictionary, *args):
        draggingSpecificallyAllowed = dictionary.get('dragging', True)
        self.dragActive = False if 'dragging' not in dictionary else dictionary.pop('dragging')
        config = ""
        for key,value in dictionary.items():   
            try:
                config += f"{key}={str(value)},"
            except:
                continue
        self.extraCode += f"\nAction Interface: dictionary={config}"
        config = ""
        for item in args:
            config += f"{item},"
        self.extraCode += f" arguments={config[:-1]}"
        self.delay = False if 'delay' not in dictionary else dictionary.pop('delay') # Allow delay for example so a color change is visible
        self.toggle = False
        self.group = None if 'group' not in dictionary else dictionary.pop('group') # Object to hold and process radio or check buttons
        self.event = None if 'event' not in dictionary else dictionary.pop('event') # Event info upon button press
        self.invisibleObject = False

        # Drag variables needing initialization
        if not draggingSpecificallyAllowed:
            self.dragActive = draggingSpecificallyAllowed
        elif self.canvas.development: 
            self.dragActive = True
        self.dragInfo = None 
        if self.dragActive:
            self.dragInfo = DragInfoClass(self, dictionary)

def testActionInterface(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    canvas = SimpleCanvas("Text GifLabel", height=500, width=500)

    # C:\Users\jeffy\OneDrive - ccu.edu\Documents\GitHub\Last-King-Project-11.0\Quiz_Content\Objects\Torch_burning.gif
    path = Path.joinpath(Path.cwd(), "Quiz_Content", "Objects")
    file = "Torch_burning.gif" 
    torchPath = Path.joinpath(path, file)
    if not torchPath.is_file():
        messagebox.showerror("GIF Player", f"File not found:\n{torchPath}", parent=canvas.window.root)
        canvas.quit()
        return 1
    torchPath = str(torchPath)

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
    testActionInterface()


""" Things to do here:
1. Place test code here
2. Implement dragging=Dictionary to keep dragging=True but allow more
3. In dictionary implement:
    useLine, useBarrier, useTarget
    lineAttributes with defaults
    ghost of Image to move or stay stationary
    Image to move or not move (but line will move)
    target and targee objects for hit, what to do (object interactions), miss
    proxy object to move instead of object
    Barriers of keepOut and keepIn in lists, easy function to check this based on boundries
    Footprint size instead of boundry box so sprite is bigger than its foorprint for moving

"""
