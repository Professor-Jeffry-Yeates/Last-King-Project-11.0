if __name__ == "__main__":
    
    import sys, os
    import tkinter as tk
    from pathlib import Path
    from tkinter import messagebox
    from CoffeeBean import * # LabelFrame, Label, Frame
    from CoffeeCanvas import * #CanvasButton, SimpleCanvas, SmartOval, GifLabel, GifImage

    gifFacing = None

class GifInterface():
    """ Interface / Mixin to add GIF functionality to a class
    Requires a GenericObject class and its functions
    """
    def __init__(self, parent, *args, **kwargs):
        self.gifCurrentState = kwargs.pop("gifstate", 'start') # When initialized, what to do by default
        self.initialRotation = kwargs.pop("rotation", 0.0) # Any initial rotation
        self.useFloatRotation = kwargs.pop("floatRotation", False) # Allow decimal rotation values not just integers as float
        self.rotationIncrement = abs(kwargs.pop("rotationIncrement", 1.0)) # Default increment used by plus and minus rotation functions
        self.currentRotation = 0.0 # Current rotation
        self.root = parent.window.root
        self.gifFrames: list[tk.PhotoImage] = [] # Displayed frames
        self.originalGifImage = [] # Original frames used for rotation
        self.originalGifReady = False # Original frames have data (lazy)
        self.gifIndex = 0 # Current frame
        self._GIF_ZERO_DELAY_MS = 100
        self.singleFrame = False # GIF is a single fram, so no animation
        self.displayFunction = None # Holds the display function for the GIF, either for a label or a canvas
        self.schedule = False # Whether to schedule the next frame or not
        self.gifStopAtEnd = False # Whether to stop at the end of the sequence or not
        # Uses states to control the GIF animation, and a dictionary to map states to functions
        self.gifStates = ["start", "pause", "stop", "reset", "resume", "hide", "show", "unhide"]
        self.gifActionDictionary = dict(
            start=self.GifStart,
            pause=self.GifPause,
            stop=self.GifStopAtSequenceEnd,
            reset=self.GifStopAndReset,
            resume=self.GifResume,
            hide=self.GifHide,
            show=self.GifShowSequence,
            unhide=self.GifUnhide
        )

    ## Used for general GIF functionality
    def GifLabelDisplayFunction(self):
        self.widget.configure(image=self.gifFrames[self.gifIndex])
    def GifImageDisplayFunction(self):
        self.reconfigure("image",self.gifFrames[self.gifIndex])

    def GifImageSetup(self):
        # Collect all the frames in a list. The PhotoImage objects must be kept alive, 
        # or they will be garbage collected and the label will go blank.
        self.displayFunction = self.GifImageDisplayFunction
        self.GifFrameSetup()

    def GifLabelSetup(self):
        # Collect all the frames in a list. The PhotoImage objects must be kept alive, 
        # or they will be garbage collected and the label will go blank.
        self.displayFunction = self.GifLabelDisplayFunction
        self.GifFrameSetup()
                
    def GifDelaySetup(self):
        # Determine delay information from frames
        self.numberOfFrames = len(self.gifFrames)
        self.singleFrame = self.numberOfFrames == 1
        path = Path.from_uri("file:///"+self.fullPath)
        self.delays = self.GifFrame_delays_ms(path)
        if len(self.delays) < len(self.gifFrames):
            self.delays.extend([self._GIF_ZERO_DELAY_MS] * (len(self.gifFrames) - len(self.delays)))
        else:
            self.delays = self.delays[: len(self.gifFrames)] 
    
    def GifFrameSetup(self):
        self.gifIndex = 0 # First frame
        frame_index = 0
        self.gifFrames.clear()
        while True:
            try:
                frame = tk.PhotoImage( file=str(self.fullPath), format=f"gif -index {frame_index}", )
            except tk.TclError:
                break
            self.gifFrames.append(frame)
            frame_index += 1
        if not self.gifFrames:
            raise tk.TclError(f"Cannot read GIF:\n{self.fullPath}")
        else:
            self.GifDelaySetup()
            self.rotateGifToDegree(self.initialRotation)
            if self.gifCurrentState == 'start':
                self.GifStart()

    def GifDisplayAndStartup(self, schedule=None):
        if schedule is not None: self.schedule = schedule
        self._after_id: str | None = None
        self.displayFunction()
        if not self.singleFrame:
            self.gifIndex += 1
            if self.gifIndex >= self.numberOfFrames: 
                self.gifIndex = 0
        if self.schedule: self.GifSchedule()

    def GifSchedule(self) -> None:
        if self.singleFrame: 
            self._after_id = None
        else:
            self._after_id = self.root.after(self.delays[self.gifIndex], self.GifAdvanceAndReschedule)

    def GifAdvanceAndReschedule(self) -> None:
        if self.singleFrame: return
        self._after_id = None
        self.gifIndex += 1
        if self.gifIndex >= self.numberOfFrames: 
            self.gifIndex = 0
            if self.gifStopAtEnd:
                self.gifStopAtEnd = False
                self.schedule = False
                return
        try: # Can error if updating the label at the same time
            self.displayFunction()
        except:
            pass
        if self.schedule: self.GifSchedule()

    def GifFrame_delays_ms(self, path: Path) -> list[int]:
        """Return one delay in milliseconds for each image in a GIF file.

        Graphic Control Extension delays are stored in centiseconds. A delay of
        0 is treated as 100 ms, which is what most viewers do.
        """
        data = path.read_bytes()
        if len(data) < 13 or data[:6] not in (b"GIF87a", b"GIF89a"):
            raise ValueError(f"Not a GIF file:\n{path}")

        packed = data[10]
        color_table = 3 * (2 ** ((packed & 0x07) + 1)) if packed & 0x80 else 0
        index = 13 + color_table
        delays: list[int] = []
        pending_ms: int | None = None

        while index < len(data):
            marker = data[index]
            if marker == 0x3B:
                break
            if marker == 0x21:
                index, pending_ms = self.GifRead_extension(data, index, path, pending_ms)
                continue
            if marker == 0x2C:
                delays.append(self._GIF_ZERO_DELAY_MS if pending_ms is None else pending_ms)
                pending_ms = None
                index = self.GifSkip_image(data, index, path)
                continue
            raise ValueError(f"Cannot read GIF:\n{path}")

        if not delays:
            raise ValueError(f"GIF has no frames:\n{path}")
        return delays

    def GifRead_extension( self, 
        data: bytes, index: int, path: Path, pending_ms: int | None ) -> tuple[int, int | None]:
        if index + 2 > len(data):
            raise ValueError(f"Cannot read GIF:\n{path}")
        label = data[index + 1]
        index += 2
        if label == 0xF9:
            if index >= len(data):
                raise ValueError(f"Cannot read GIF:\n{path}")
            block_size = data[index]
            block = self.GifTake(data, index + 1, block_size, path)
            delay_cs = int.from_bytes(block[1:3], "little") if len(block) >= 3 else 0
            pending_ms = delay_cs * 10 or self._GIF_ZERO_DELAY_MS
            index += 1 + block_size
            if index < len(data) and data[index] == 0:
                index += 1
            return index, pending_ms

        while True:
            if index >= len(data):
                raise ValueError(f"Cannot read GIF:\n{path}")
            block_size = data[index]
            index += 1
            if block_size == 0:
                return index, pending_ms
            self.GifTake(data, index, block_size, path)
            index += block_size

    def GifSkip_image(self, data: bytes, index: int, path: Path) -> int:
        if index + 10 > len(data):
            raise ValueError(f"Cannot read GIF:\n{path}")
        packed = data[index + 9]
        index += 10
        if packed & 0x80:
            index += 3 * (2 ** ((packed & 0x07) + 1))
        if index >= len(data):
            raise ValueError(f"Cannot read GIF:\n{path}")
        index += 1  # LZW minimum code size
        while True:
            if index >= len(data):
                raise ValueError(f"Cannot read GIF:\n{path}")
            block_size = data[index]
            index += 1
            if block_size == 0:
                return index
            index += block_size

    def GifTake(self, data: bytes, index: int, size: int, path: Path) -> bytes:
        end = index + size
        if end > len(data):
            raise ValueError(f"Cannot read GIF:\n{path}")
        return data[index:end]

    ##################################################
    # Specific commands to control the GIF animation
    def GifStart(self, *args) -> None:
        """Start the animation from its current frame"""
        if not self.visible:
            self.unhide()
        if self.singleFrame: 
            self.displayFunction()
        else:
            self.GifDisplayAndStartup(schedule=True)

    def GifPause(self, *args) -> None:
        """Pause the animation where it is currently paused, restart at the next frame."""
        if self.singleFrame: return
        self.schedule = False
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None

    def GifStopAtSequenceEnd(self, *args) -> None:
        """Stop the animation once its reached its last frame, set up to start at the first frame."""
        if self.singleFrame: return
        self.gifStopAtEnd = True

    def GifClose(self, *args) -> None:
        self.GifPause()
        self.root.destroy()

    def GifStopAndReset(self, *args) -> None:
        """Halt the animation at its current frame, set up to start at the beginning frame."""
        if self.singleFrame: return
        if self.visible:
            self.GifPause()
            self.gifIndex = 0

    def GifResume(self, *args) -> None:
        """Continue the animation from its current frame. Unhide if visible."""
        if self.singleFrame: return
        if not self.visible:
            self.GifUnhide()
        self.GifDisplayAndStartup(schedule=True)

    def GifHide(self, *args) -> None:
        """If not visible, stop at the last frame and hide the window title bar, set up to start at the first frame."""
        if self.visible:
            self.GifStopAtSequenceEnd()
            self.hide()

    def GifShowSequence(self, *args) -> None:
        """Show at the current of frame with no movement, set up to start at the next frame. Unhide if visible.
        If directly called, the argument is the sequence number to display, if it is viable"""
        if self.singleFrame: return
        if not self.visible:
            self.unhide()
        self.GifPause()
        self.gifIndex = 0
        if len(args) > 0:
            if isinstance(args[0], int):
                if 0 <= args[0] < len(self.gifFrames):
                    self.gifIndex = args[0]
        self.displayFunction()

    def GifUnhide(self, *args) -> None:
        """Unhide if visible at the current frame the window, set up to start at the next frame."""
        if not self.visible:
            self.unhide()
            self.GifResume()

    def GifState(self, state: str, *args) -> None:
        """Set the state of the GIF animation."""
        if self.singleFrame: return
        GifState = state.lower()
        if GifState in self.gifActionDictionary:
            self.gifCurrentState = GifState
            action = self.gifActionDictionary.get(GifState)
            if action:
                action()

    def GifRotatePlus(self, degrees: float | None, *args) -> None:
        """Rotate the graphic by a positive degree (if rotation is allowed)."""
        useDegrees = degrees if isinstance(degrees,float) else self.rotationIncrement
        useDegrees = abs(useDegrees)
        self.rotateGifByDegree(useDegrees)

    def GifRotateMinus(self, degrees: float | None, *args) -> None:
        """Rotate the graphic by a positive degree (if rotation is allowed)."""
        useDegrees = degrees if isinstance(degrees,float) else self.rotationIncrement
        useDegrees = -abs(useDegrees)
        self.rotateGifByDegree(useDegrees)
    
    # Overload the rotate method to rotate all frames of the GIF if rotation is allowed
    def rotateGifByDegree(self, degrees: float, *args) -> None:
        """Rotate the graphic by the specified degree."""
        if PIL_available and degrees != 0.0:

            useDegrees = degrees
            if not self.useFloatRotation:
                useDegrees = float(int(useDegrees))
            useDegrees += self.currentRotation
            self.rotateGifToDegree(useDegrees)

    # Actual function to rotate based on a degree and the original frames modified
    def rotateGifToDegree(self, degrees: float, *args) -> None:
        """Rotate the graphic to the specified degree.
        The image will rotate within its box, so if the box is too small, the image is cutoff."""
        if PIL_available and degrees != self.currentRotation:
            schedule = self.schedule
            self.GifPause()

            useDegrees = degrees
            if not self.useFloatRotation:
                useDegrees = float(int(useDegrees))
            self.currentRotation = useDegrees

            while self.currentRotation < 0.0 or self.currentRotation > 360.0:
                if self.currentRotation < 0.0:
                    self.currentRotation += 360.0
                elif self.currentRotation > 360.0:
                    self.currentRotation -= 360.0
    
            if not self.originalGifReady:
                self.originalGifImage.clear()
                for frame in self.gifFrames:
                    self.originalGifImage.append(ImageTk.getimage(frame))
                self.originalGifReady = True

            for item in range(len(self.gifFrames)):
                image = self.originalGifImage[item]
                newPILImage = image.rotate(self.currentRotation)
                self.gifFrames[item] = ImageTk.PhotoImage(newPILImage)
            self.GifDisplayAndStartup(schedule=schedule)

    #Overload Image.rotate as all frames must be rotated.
    def rotate(self, cc_degrees, useCurrent=False):
        self.rotateGifToDegree(cc_degrees)

def testGifInterface(argv: list[str] | None = None) -> int:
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
    testGifInterface()

""" Things left to do here:
1. For changes using a file, read in separetly into a new list then replace the frames
step by step in the loop from that list. Seamless. Clear temp list when done.
2. Deveope a message that sends to file during production
3. Include variables for sdtart end stopping indexes
4. PIL: spin, cpin_cc, fade in/out, resize, retime
5. Reload from original and reset variables
6. GifDetails to see the details of the GIF, including the delays, frames, and number of frames
7. GifDetailChange to change the GIF file and reload the frames, delays, and other properties

"""