# Game support classes
if __name__ == "__main__":
    
    import sys, os, json
    import tkinter as tk
    from pathlib import Path
    from tkinter import messagebox
    from CoffeeBean import * # LabelFrame, Label, Frame
    from CoffeeCanvas import * #CanvasButton, SimpleCanvas, SmartOval, GifLabel, GifImage

__version__ = '11.0'
import os, random
from MultitaskingClasses import ThreadClass
import pygame

#Music and sound effects
class SoundMixerClass:
    """Class to handle music and sound effects based on pygame.mixer,  Major function calls are:
        chooseTheme() - Choose a theme, by default the first theme is loaded and ready, but music and sounds must be specifically started
        playContinuousMusic(self, name=None, volume=None) - Repeat music, commonly used for background music
        playMusic(self, name=None, volume=None, loops=1) - Specific music generally played once, not repeated unless loops is set to -1
        playSound(self, name, *args, volume=None, loops=0, **kwargs) - Play a specific sound, generally once but can be looped
        scheduleRandomSound(self, sound) - Schedule with timing control. The sound must have been defined as a random sound
        quit() - End using sound.
        
        Example: mixer = SoundMixerClass()  #  Use class with current working directory
        Example: mixer = SoundMixerClass(theme=some_name, 'Music Path'=some_path, 'Sound Path'=some_path)
        Example: mixer = SoundMixerClass(data, quiz)
    
    If only one path provided, both use the same path. No path defaults to the current working directory. 
    There are many specific pygame commands that can be used to control the music and sound effects.
    FUTURE: These calls should be replaced with calls to a more simple sound/music library.
    """
    
    def _extractParameter( text ):
        """ Extract the parameter from a string like "gold(100)" or message(Hello there) and 
        return the tuple parameter as the lower case text and either an integer or text.   
        If no text return no and if no parameter is found, return None for it."""
        if text is None: return None, None
        text = text.strip()
        leftParen = text.find("(")
        if leftParen < 0: return text,None
        rightParen = text.find(")")
        if rightParen < 0: return text,None
        parameter = text[leftParen+1:rightParen]
        usefulText = text[:leftParen]
        if len(parameter) == 0: return usefulText,None
        if not parameter.isdigit(): return usefulText,parameter
        try:
            number = int(parameter)
            return usefulText, number
        except ValueError:
            return usefulText,parameter
    _extractParameter = staticmethod(_extractParameter)

    def __init__(self, data=None, **kwargs):
        pygame.mixer.pre_init()
        pygame.mixer.init(channels=20)
        
        # To allow this class to be stand-alone, without a data class, logError is just a print and no randomSounds
        # Without a quiz or data, paths depend on kwargs and defaults to the current working directory
        if data is None:
            self.data = None
            self.logError = lambda a : print(a)
            self.randomSoundAllowed = False
            self.currentThemeName = kwargs.get("theme", None)
            self.musicSource = kwargs.get("Music Path", None)
            self.soundSource = kwargs.get("Sounds Path", self.musicSource )
        else:
            self.data = data.setResource('soundMixer', self)
            self.logError = self.data.logError
            self.randomSoundAllowed = True
            if ( quiz := data.getResource('quiz')): # If None, get music data directly from kwargs
                self.currentThemeName = kwargs.get("theme", quiz["Theme"])
                self.musicSource = quiz.get("Music Path", None)
                self.soundSource = quiz.get("Sounds Path", None)
            else:
                self.currentThemeName = kwargs.get("theme", None)
                self.musicSource = kwargs.get("Music Path", None)
                self.soundSource = kwargs.get("Sounds Path", self.musicSource )
                
        #default = os.getcwd
        if self.musicSource is None: self.musicSource = self.soundSource
        if self.soundSource is None: self.musicSource = os.getcwd()
        if self.musicSource is None: self.musicSource = os.getcwd()

        self.soundChannels = dict() # Dictionary of currently playing (name:channel)
        self.standardVolume = 5
        self.themes = {}
        self.music = {}
        self.sounds = {}
        self.currentMusicName = kwargs.get("music", None)
        self.lastThemeName = None
        self.continuousMusicThread = None
        self.continuousSoundThread = None
        self.playingSoundThread = None

        self.musicFiles = []
        self.soundFiles = []
        self.musicChannels = []
        
        if self.musicSource is not None and self.soundSource is not None:
            if data.music is not None and len(data.music) > 0: self.initializeMusic(data.music, self.musicSource)
            if data.sounds is not None and len(data.sounds) > 0: self.initializeSounds(data.sounds, self.soundSource)
            if data.soundtracks is not None and len(data.soundtracks) > 0: self.initializeSoundtracks(data.soundtracks)
            self.setupMixer()
        else:
            pass # Error, source folder not found
        self.chooseTheme(self.currentThemeName) # Choose the first theme, usually only one
        self.playContinuousMusic(self.currentMusicName) # Start the music playing   
    def _log(self, message):
           if self.data is None:
               print(message)
           else:
               try:
                   self.data.logError(message)
               except Exception:
                    self._log(message)
    ###############  Soundracks containing Themes  ####################
    def initializeSoundtracks(self, soundtrackList):
        """The Sountrack list contains multiple themes in dictionary form, each with its own music and sounds
        Save a copy of each theme and then setup to load up all sounds and music for the theme in use."""
        for theme in soundtrackList:
            self.themes[theme["Theme"]] = theme
            self._loadThemeResources(theme)

    def _loadThemeResources(self, theme):
        # Music: csv of fileName(name)
        musicCSV = theme.get("Music", None)
        if musicCSV:
            for musicPair in musicCSV.split(","):
                name, fileName = self._extractParameter(musicPair)
                if name is None: name = fileName
                existing = self.music.get(fileName, None)
                if existing is None:
                    self.addMusic(self.musicSource, name=name, filename=fileName)
                else:
                    self.music[name] = existing
                if name.startswith("Theme"):
                    if ( validFile := self.validSoundFileName(sourceFolder=self.musicSource, filename=fileName)):
                        self.addMusic(self.musicSource, name=fileName, filename=validFile)

        # Sounds: csv of fileName(name)
        soundCSV = theme.get("Sounds", None)
        if soundCSV:
            for soundPair in soundCSV.split(","):
                fileName, name = self._extractParameter(soundPair)
                if name is None: name = fileName
                existing = self.sounds.get(fileName, None)
                if existing is None:
                    self.addSound(self.soundSource, name=name, filename=fileName)
                else:
                    self.sounds[name] = existing

        # Random: csv of fileName(first-last)   (optional)
        soundCSV = theme.get("Random", None)
        if soundCSV:
            for soundPair in soundCSV.split(","):
                soundName, randomRange = self._extractParameter(soundPair)
                try:
                    first, last = map(int, str(randomRange).split("-"))
                except (ValueError, AttributeError):
                    self._log(f"SoundMixerClass.initializeSoundtracks: Invalid random range for sound >>{soundName}<<.")
                else:  # File name is also the name for random sounds
                    self.addSound(self.soundSource, name=soundName, filename=soundName, randomList=[first, last])
                
    ###############  Themes  ####################
    def chooseTheme(self, themeName='Default'):
        """Choose a specific theme for the sound mixer."""
        if themeName == self.currentThemeName: return
        if themeName is None: return
        startTheme = False
        self.currentThemeName = None
        self.currentMusicName = None

        if themeName == 'Default':  # The first theme; everything is already loaded
            if len(self.themes) > 0:
                themeName = None
                for theme,dictionary in self.themes.items():
                    if themeName is None: themeName = theme
                    defaultKeyword = dictionary.get("DefaultSoundtrack", False)
                    if defaultKeyword:
                        themeName = theme
                        break
                startTheme = True
            else:
                self._log("SoundMixerClass.chooseTheme: No themes available to choose as Default.")
        elif themeName in self.themes:
            startTheme = True
        else:
            self._log(f"SoundMixerClass.chooseWithinTheme: Theme {themeName} is not available")
        
        if startTheme:
            theme = self.themes[themeName]
            if ( musicString := theme.get("Music", None) ):
                if len(musicString) > 0:
                    musicList = musicString.split(",")
                    _, music = self._extractParameter(musicList[0])
                    self.currentThemeName = themeName
            if self.currentThemeName is None:
                self._log(f"SoundMixerClass.chooseWithinTheme: Theme {themeName} has no music.")

            self._randomSoundAvailable = (len(theme.get("Random", "")) > 0)

    def chooseWithinTheme(self, interiorTheme):                
        """Choose a specific interior theme within the current theme."""
        if self.currentThemeName is None:
            self._log("SoundMixerClass.chooseWithinTheme: No current theme to choose from.")
            return
        else:
            theme = self.themes[self.currentThemeName]
            musicCSV = theme.get("Music", None)
            success = False
            if interiorTheme == "Default":
                interiorTheme = theme.get("Default","Theme_01")
            if musicCSV:
                for musicPair in musicCSV.split(","):
                    themeNumber, music = self._extractParameter(musicPair)
                    if themeNumber == interiorTheme:
                        self.playContinuousMusic(newMusic=music)
                        success = True
                        break
            if not success:
                self._log(f"SoundMixerClass.chooseWithinTheme: No music found for interior theme >>{interiorTheme}<< in current theme >>{self.currentThemeName}<<.")

    ###############  Sounds  ####################
    def initializeSounds(self, soundList, sourceFolder):
        for sound in soundList:
            randomList = sound.get("Random", [])
            name = sound.get('Name', None)
            filename = sound.get('Resource', None)
            if name is not None and filename is not None:
                self.addSound(sourceFolder, name=name, filename=filename, randomList=randomList)

    def addSound(self, sourceFolder=None, name=None, filename=None, randomList=None):
        """Add a sound to the sound mixer."""
        extensions = ['mp3', 'ogg', 'wav', 'aiff', 'mp4']
        path = self.soundSource if sourceFolder is None else sourceFolder
        if name is not None and filename is not None:
            extensionFound = filename.find(".") >= 0
            if not extensionFound:
                for extension in extensions:
                    filename += "." + extension
                    filepath = os.path.join(path, filename)
                    extensionFound = os.path.exists(filepath)
                    if extensionFound: break
            if extensionFound:
                self.sounds[name] = {'path':filepath, 'randomList':randomList}
            else:
                self._log("SoundMixerClass.addSound: No current sound to choose.")
                
    def scheduleRandomSound(self):
        if self._randomSoundAvailable:
            # From the current theme, get the list of sounds. If none, log error and return. If 1, choose that cound. if more than 1, randomly choose one.
            theme = self.themes.get(self.currentThemeName, None)
            if theme is None:
                self._log(f"SoundMixerClass.scheduleRandomSound: No current theme to choose from.")
                self._randomSoundAvailable = False
                return

            randomSounds = theme.get("Random", [])
            if len(randomSounds) == 0:
                self._log(f"SoundMixerClass.scheduleRandomSound: No random sounds found in current theme >>{self.currentThemeName}<<.")
                self._randomSoundAvailable = False
                return
            else:
                randomSoundsList = randomSounds.split(",")
                length = len(randomSoundsList)
                if length == 0:
                    self._log(f"SoundMixerClass.scheduleRandomSound: No random sounds found in current theme >>{self.currentThemeName}<<.")
                    self._randomSoundAvailable = False
                    return
                else:
                    # "Rous_skitter_18(30-60),Laugh_05(100-400)"
                    soundName = random.choice(randomSoundsList)
                    name,randomly = self._extractParameter(soundName)
                    
                    if self.data is None:
                        self.playSound(name=name)
                    else:
                        try:
                            function = [self.playSound, self.data.control.reschedule]
                            self.data.control.add(name, 0, -1, function, name, randomly[0], randomly[1])
                        except:
                            self._log(f"SoundMixerClass.scheduleRandomSound: random sounds failed in current theme >>{self.currentThemeName}<<.")

    ###############  Music  ####################
    def initializeMusic(self, musicList, sourceFolder):
        for music in musicList:
            name = music.get('Name', None)
            filename = music.get('Resource', None)
            if name is not None and filename is not None:
                self.addMusic(sourceFolder, name=name, filename=filename)

    def validSoundFileName(self, sourceFolder=None, filename=None ):
        extensions = ['wav', 'mp3', 'aiff', 'mp4', 'ogg', 'flac']
        filepath = ""
        returnFilename = None
        tryFileName = None
        path = self.musicSource if sourceFolder is None else sourceFolder
        if filename is not None:
            extensionFound = filename.find(".") >= 0
            if extensionFound:
                tryFileName = filename
                filepath = os.path.join(path, tryFileName)
                extensionFound = os.path.exists(filepath)
            else:
                for extension in extensions:
                    tryFileName = filename + "." + extension
                    filepath = os.path.join(path, tryFileName)
                    extensionFound = os.path.exists(filepath)
                    if extensionFound: break
            if extensionFound:
                returnFilename = tryFileName
        return returnFilename

    def addMusic(self, sourceFolder=None, name=None, filename=None):
        path = self.musicSource if sourceFolder is None else sourceFolder
        if name is not None and filename is not None:
            if ( validName := self.validSoundFileName(sourceFolder=path, filename=filename)):
                filepath = os.path.join(path, validName)
                self.music[name] = {'path':filepath}
            else:
                self._log(f"SoundMixerClass.addMusic: No valid extension for music {name} with file {filename}.")

    ###############  pygame controls  ####################
    def setupMixer(self):
        """Setup pygame for sound and music."""
        self.loadSounds(**self.sounds)
        self.loadMusicFiles(**self.music)

    def quit(self, *args, **kwargs):
        self.stopMusic()
        self.stopSound()
        pygame.quit()

    def checkIfMixerIsReady(self):
        result =  pygame.mixer.get_init() 
        return result is not None 
    
    def isMixerBusyMixing(self):
        return pygame.mixer.get_busy()
    
    def stopAllSounds(self, *args, **kwargs):
        pygame.mixer.stop()

    def pauseAllSounds(self, *args, **kwargs):
        pygame.mixer.pause()
    def mute(self, *args, **kwargs):
        pygame.mixer.pause()

    def unmute(self, *args, **kwargs):
        pygame.mixer.pause()
    def unpauseAllSounds(self, *args, **kwargs):
        pygame.mixer.pause()

    def fadeAllSounds(self, *args, time=1000, **kwargs):
        pygame.mixer.fadeout(time)

    def setStandardVolume(self, volume):
        if volume in [0,1,2,3,4,5,6,7,8,9,10]:
            number = volume / 10
            self.standardVolume = number
            pygame.mixer.music.set_volume(number)
        else:
            raise Exception("Volume must be between 0 and 10")
    
    def setVolume(self, volume):
        if 0.0 <= volume <= 1.0:
            pygame.mixer.music.set_volume(volume)
        else:
            raise Exception("Volume must be between 0.0 and 1.0")
    ###############  pygame Music  ####################
    def stopMusic(self, *args, **kwargs):
        if self.continuousMusicThread is not None:
            if self.continuousMusicThread.is_alive():
                self.continuousMusicThread.stop()
            self.continuousMusicThread = None
        pygame.mixer.music.stop()

    # Play the selected music, current music, or the first music
    def playMusic(self, *args, name=None, volume=None, loops=1, **kwargs):
        if name is None:
            if len(args) == 1:
                name = args[0]
            elif self.currentMusicName is not None:
                 name = self.currentMusicName
            elif len(self.music) > 0:
                # Use the theme and get the default theme
                if self.currentThemeName is None:
                    self.chooseTheme("Default")
                    self.chooseWithinTheme("Default")
                    return
                else:
                    self.chooseWithinTheme("Default")
                    if self.currentMusicName is not None:
                        return
                if self.currentMusicName is None:
                    nameList = list(self.music.keys())
                    name = nameList[0] # First one in the list
            
        if name in self.music.keys():
            musicFileDictionary = self.music[name]
            if isinstance(musicFileDictionary, dict):
                path = musicFileDictionary["path"]
            else:
                path = musicFileDictionary
            pygame.mixer.music.load(path)
            self.currentMusicName = name
            if volume in [0,1,2,3,4,5,6,7,8,9,10]:
                number = volume / 10
                pygame.mixer.music.set_volume(number)
            elif self.standardVolume is not None:
                pygame.mixer.music.set_volume(self.standardVolume)
            pygame.mixer.music.play(loops)

    def playContinuousMusic(self, newMusic, *args, volume=3, loops=0, **kwargs):
        if newMusic is not None and newMusic != self.currentMusicName:
            if newMusic in self.music:
                self.fadeOutMusic(500)
                self.stopMusic()
                self.currentMusicName = newMusic
                pygame.mixer.music.load(self.music[newMusic])
                self.continuousMusicThread = ThreadClass(self.playContinuousThreadedMusic, newMusic, volume)
       
    def playContinuousThreadedMusic(self, name, volume):
        pygame.mixer.music.load(self.music[name])
        if volume in [0,1,2,3,4,5,6,7,8,9,10]:
            number = volume / 10
            pygame.mixer.music.set_volume(number)        
        elif self.standardVolume is not None:
            pygame.mixer.music.set_volume(self.standardVolume)
        pygame.mixer.music.play(-1)

    def pauseMusic(self, *args, **kwargs):
        pygame.mixer.music.pause()

    def unpauseMusic(self, *args, **kwargs):
        pygame.mixer.music.unpause()

    def setMusicVolume_0to10(self, volume):
        if volume in[0,1,2,3,4,5,6,7,8,9,10]:
            number = volume / 10
            pygame.mixer.music.set_volume(number)
        else:
            raise Exception("Volume must be between 0 and 10")

    def getMusicVolume(self):
        number = pygame.mixer.music.get_volume()
        return int(number * 10)
    
    def fadeOutMusic(self, *args, time=500, **kwargs):
        pygame.mixer.music.fadeout(time)
    
    def fadeInMusic(self, *args, time=500, **kwargs):
        pygame.mixer.music.play(fade_ms=time)   

    #################### pygame Channels ####################
    def getUnusedChannel(self): # After 8, recycle least used channel
        channel = pygame.mixer.find_channel()
        for key,value in self.soundChannels.items():
            if value == channel:
                sound = self.sounds[key]
                sound.stop()
                sound = None
                self.sounds.delete(key)
                self.soundChannels.delete(key)
        return channel

    def isChannelBusy(self, channel):
        return channel.get_busy()
    
    def playChannel(self, channel=None, name=None, volume=None, loops=0, maxtime=0, fade_ms=0):
        useChannel = self.soundChannels[name] if channel is None else channel
        if name is not None or useChannel is None:
            sound = self.sounds[name]
            if useChannel is None:
                useChannel = self.getUnusedChannel()
                self.soundChannels[name] = useChannel
                sound = self.sounds[name]
        if volume in[0,1,2,3,4,5,6,7,8,9,10]:
            number = volume / 10
            useChannel.set_volume(number)
        elif self.standardVolume is not None:
            pygame.mixer.music.set_volume(self.standardVolume)
        useChannel.play(sound, loops=loops, maxtime=maxtime, fade_ms=fade_ms)

    def stopChannel(self, channel):
        channel.stop()

    def pauseChannel(self, channel):
        channel.pause()

    def unpauseChannel(self, channel):
        channel.unpause()

    def fadeOutChannel(self, channel, time=500):
        channel.fadeout(time)

    def fadeInChannel(self, channel, time=500):
        channel.fadein(time)

    def getChannelVolume_0to10(self, channel):
        number = channel.get_volume()
        return int(number * 10)

    def setChannelVolume_0to10(self, channel, volume):
        if volume in [0,1,2,3,4,5,6,7,8,9,10]:
            number = volume / 10
            channel.set_volume(number)
        else:
            raise Exception("Volume must be between 0 and 10")

    def getSoundAtChannel(self, channel):
        return channel.get_sound()

    def queueSoundAtChannel(self, channel, sound):
        channel.queue(sound)

    def getQueuedSoundsAtChannel(self, channel):
        return channel.get_queue()

    #################### pygame Sounds ####################
    def loadSound(self, name, file):
        try:
            sound = pygame.mixer.Sound(file)
            self.sounds[name] = sound
        except:
            self.logError("SoundMixerClass.loadSound: Sound file not found >>" + file + "<<.")

    def removeAllSounds(self):
        self.sounds.clear()
        self.soundChannels.clear()
        
    def playSound(self, *args, name=None, volume=3, loops=0, **kwargs):
        if name is None:
             if len(args) == 1:
                name = args[0]
        # make a thread and run the playThreadSound method
        nameCheck = self.sounds.get(name, None)
        if nameCheck is None:
            print(f"playSound() error: Sound not found >>{name}<<")
            pass
        else: # self.playingSoundThread is None:
            if type(nameCheck) == dict: # Convert file name in dictionary to a new channel
                self.loadSound(name, nameCheck['path'])
            self.playingSoundThread = ThreadClass(self.playThreadSound, name, volume, loops)

    def playThreadSound(self, name, volume, loops):
        if name in self.soundChannels:
            channel = self.soundChannels[name]
            if volume in [0,1,2,3,4,5,6,7,8,9,10]:
                number = volume / 10
                channel.set_volume(number)
            elif self.standardVolume is not None:
                pygame.mixer.music.set_volume(self.standardVolume)
            channel.play(self.sounds[name], loops)
        elif name in self.sounds:
            channel = self.getUnusedChannel()
            self.soundChannels[name] = channel
            if volume in [0,1,2,3,4,5,6,7,8,9,10]:
                number = volume / 10
                channel.set_volume(number)
            elif self.standardVolume is not None:
                pygame.mixer.music.set_volume(self.standardVolume)
            channel.play(self.sounds[name], loops)
            pass
        else:
            raise Exception("Sound file not found: " + name)
  
    def stopSound(self, *args, name=None, **kwargs):
        if name is None:
            self.stopAllSounds()
        elif name in self.soundChannels:
            if self.playingSoundThread is not None:
                self.playingSoundThread.stop() # Only works on the last sound
                self.playingSoundThread = None
            channel = self.soundChannels[name]
            channel.stop()

    def pauseSound(self, name, *args, **kwargs):
        if name in self.soundChannels:
            channel = self.soundChannels[name]
            channel.pause()

    def unpauseSound(self, name, *args, **kwargs):
        if name in self.soundChannels:
            channel = self.soundChannels[name]
            channel.unpause()

    def fadeOutSound(self, name, *args, time=500, **kwargs):
        if name in self.soundChannels:
            channel = self.soundChannels[name]
            channel.fadeout(time)

    def fadeInSound(self, name, *args, time=500, **kwargs):
        if name in self.soundChannels:
            channel = self.soundChannels[name]
            channel.fadein(time)

    def setSoundVolume_0to10(self, name, volume, *args, **kwargs):
        if name in self.soundChannels:
            channel = self.soundChannels[name]
            if volume in [0,1,2,3,4,5,6,7,8,9,10]:
                number = volume / 10
                channel.set_volume(number)
        else:
            raise Exception("Sound not found: " + name)        

    def getSoundVolume_0to10(self, name):
        if name in self.soundChannels:
            channel = self.soundChannels[name]
            number = channel.get_volume()
            return int(number * 10)
        
    # save a dictionary of up to 8 sounds
    def loadSounds(self, **wargs):
        count = 0
        for key,nameDictionary in wargs.items():
            self.loadSound(key, nameDictionary['path'])
            channel = self.getUnusedChannel()
            self.soundChannels[key] = channel
            count += 1
            if count >= 8: break

    def saveMusicFile(self, name, file):
        self.musicFiles[name] = file

    def removeMusicFile(self, name):
        if name in self.musicFiles:
            del self.musicFiles.delete[name]
        if self.currentMusicName == name:
            self.stopMusic()
            self.currentMusicName = None

    def removeAllMusic(self):
        for name in self.musicFiles:
            self.removeMusicFile(name)
        self.musicFiles.clear()
        self.musicChannels.clear()

    def loadMusic(self, name, file):
        self.music[name] = file
        if self.currentMusicName is None:
            pygame.mixer.music.load(self.music[name])

    def loadMusicFiles(self, **wargs):
        for key,nameDictionary in wargs.items():
            self.loadMusic(key, nameDictionary['path'])

########################## Test Sound Mixer Interface ##########################
class testSoundMixer(SoundMixerClass):
    def __init__(self):
        super().__init__()
        self.canvas = SimpleCanvas("Text GifLabel", height=900, width=730)

        # Open the local game file from this directory which is in JSON format 
        self.instructionFolder = os.path.join(os.getcwd(),"Quiz_Content")
        self.instructionFilePath = os.path.join(self.instructionFolder,"GameObjects.json")
        self.musicFilePath = os.path.join(self.instructionFolder,"Music")
        self.soundsFilePath = os.path.join(self.instructionFolder,"Sounds")
        self.musicSource = self.musicFilePath
        self.soundSource = self.soundsFilePath
        self.graphicsDisplayed()
        self.canvas.window.root.deiconify()
        self.canvas.mainloop()

    def loadThemes(self):
        if len(self.themes) == 0:
                    
            # Open the local game file from this directory which is in JSON format 
            try:
                with open(self.instructionFilePath, "r") as f: data = json.load(f)
            except:
                 self._log(f"Error: Game filenot found.")
            else:
                self.initializeMusic(data["Music"], self.musicFilePath)
                self.initializeSounds(data["Sounds"], self.soundsFilePath)
                self.initializeSoundtracks(data["Soundtracks"])
                self.setupMixer() 

    ##################################################################

    def volume_1(self, *args): self.setVolume(0.1)
    def volume_3(self, *args): self.setVolume(0.3)
    def volume_5(self, *args): self.setStandardVolume(5)
    def volume_8(self, *args): self.setVolume(0.8)
    def volume_10(self, *args):self.setVolume(1.0)

    def prairie(self, *args):
       self.playMusic("Prairie_breeze")

    def danger(self, *args):
       self.playMusic("Danger")

    def beach(self, *args):
       self.playMusic("Beach")

    def market(self, *args):
       self.playMusic("Market")

    def claxon(self, *args):
       self.playSound("Claxon")

    def door(self, *args):
       self.playSound("Door")

    def laugh(self, *args):
       self.playSound("Laugh")

    def Rous_skitter_18(self, *args):
       self.playSound("Rous_skitter_18")

    def addDoom(self, *args):
       self.addMusic(self.musicFilePath, name="Doom", filename="Doom_Full")
       
    def playDoom(self, *args):
        self.playMusic(name="Doom")

    def play(self, *args):
       self.playMusic()

    def stop(self, *args):
       self.stopMusic()

    def pause(self, *args):
       self.pauseMusic()

    def resume(self, *args):
       self.unpauseMusic()

    def fadein(self, *args):
       self.fadeInMusic(time=2000)

    def fadeout(self, *args):
       self.fadeOutMusic(time=2000)

    def themeKing(self, *args):
        self.loadThemes()
        self.chooseTheme("Last King")

    def themeQuest(self, *args):
        self.loadThemes()
        self.chooseTheme("Quest")

    def theme_01(self, *args):
       self.chooseWithinTheme("Theme_01")

    def theme_02(self, *args):
       self.chooseWithinTheme("Theme_02")

    def theme_03(self, *args):
       self.chooseWithinTheme("Theme_03")
       
    def defaultMusic(self, *args):
       self.chooseWithinTheme("Default")

    def chooseDefaultTheme(self, *args):
       self.chooseTheme("Default")

    def fantasy(self, *args):
        self.themeQuest()
        self.playMusic(name="Fantasy_wind")

    def randomSound(self, *args):
       self.scheduleRandomSound()

    def doom(self, *args): #sourceFolder, name=None, filename=None
        self.addMusic(self.musicFilePath, name="Doom", filename="Doom_Full")
        self.playMusic("Doom")
    ########################################################


    def graphicsDisplayed(self):

        Text( self.canvas, 350,20, text="Sound Mixer Test", font="Arial 26", fill="Black", anchor="c")

        Text( self.canvas, 20,80, text="Set Volume:", font="Arial 24", fill="Black", anchor="w")
        CanvasButton( self.canvas, (210,50), (240,90), text="1", shape=Squaricle,
                                              pushButton="Red", pushText="Black", action=self.volume_1)
        CanvasButton( self.canvas, (250,50), (290,90), text="3", shape=Squaricle,
                                              pushButton="Red", pushText="Black", action=self.volume_3)
        CanvasButton( self.canvas, (300,50), (340,90), text="5", shape=Squaricle,
                                              pushButton="Red", pushText="Black", action=self.volume_5)
        CanvasButton( self.canvas, (350,50), (390,90), text="8", shape=Squaricle,
                                              pushButton="Red", pushText="Black", action=self.volume_8)
        CanvasButton( self.canvas, (400,50), (440,90), text="10", shape=Squaricle,
                                              pushButton="Red", pushText="Black", action=self.volume_10)

        Text( self.canvas, 350,120, text="PLAY MUSIC", font="Arial 24", fill="Black", anchor="c")
        CanvasButton( self.canvas, (20,150), (120,190), text="Prairie", shape=SmartOval, fill="LightRed",
                                      pushButton="Red", pushText="Black", action=self.prairie)
        CanvasButton( self.canvas, (140,150), (240,190), text="Danger", shape=SmartOval, fill="LightRed",
                                              pushButton="Red", pushText="Black", action=self.danger)
        CanvasButton( self.canvas, (260,150), (360,190), text="Beach", shape=SmartOval, fill="LightRed",
                                              pushButton="Red", pushText="Black", action=self.beach)
        CanvasButton( self.canvas, (380,150), (480,190), text="Market", shape=SmartOval, fill="LightRed",
                                              pushButton="Red", pushText="Black", action=self.market)
        
        Text( self.canvas, 350,220, text="PLAY SOUNDS", font="Arial 24", fill="Black", anchor="c")
        CanvasButton( self.canvas, (20,250), (120,280), text="Claxon", shape=SmartOval, fill="LightGreen",
                                      pushButton="Red", pushText="Black", action=self.claxon)
        CanvasButton( self.canvas, (140,250), (240,280), text="Door", shape=SmartOval, fill="LightGreen",
                                      pushButton="Red", pushText="Black", action=self.door)
        CanvasButton( self.canvas, (260,250), (360,280), text="Laugh", shape=SmartOval, fill="LightGreen",
                                      pushButton="Red", pushText="Black", action=self.laugh)
        CanvasButton( self.canvas, (380,250), (480,280), text="Rous", shape=SmartOval, fill="LightGreen",
                                      pushButton="Red", pushText="Black", action=self.Rous_skitter_18)
        CanvasButton( self.canvas, (500,250), (620,280), text="Stop Sound", shape=Squaricle, fill="Red",
                                      pushButton="White", pushText="Red", action=self.stopSound)

        Text( self.canvas, 350,320, text="MUSIC/SOUND CONTROLS", font="Arial 24", fill="Black", anchor="c")
        CanvasButton( self.canvas, (20,350), (110,390), text="Add Doom", shape=Squaricle,
                                      pushButton="Red", pushText="Black", action=self.addDoom)
        CanvasButton( self.canvas, (20,410), (110,450), text="Play Doom", shape=Squaricle,
                                      pushButton="Red", pushText="Black", action=self.playDoom)
        
        CanvasButton( self.canvas, (120,350), (210,390), text="Play", shape=Squaricle,
                                      pushButton="Red", pushText="Black", action=self.play)
        CanvasButton( self.canvas, (220,350), (310,390), text="Stop", shape=Squaricle, fill="LightBlue",
                                      pushButton="Red", pushText="Black", action=self.stop)
        CanvasButton( self.canvas, (322,350), (410,390), text="Pause", shape=Squaricle, fill="LightBlue",
                                      pushButton="Red", pushText="Black", action=self.pause)
        CanvasButton( self.canvas, (420,350), (510,390), text="Resume", shape=Squaricle, fill="LightBlue",
                                      pushButton="Red", pushText="Black", action=self.resume)
        CanvasButton( self.canvas, (520,350), (610,390), text="Fade-in", shape=Squaricle, fill="LightBlue",
                                      pushButton="Red", pushText="Black", action=self.fadein)
        CanvasButton( self.canvas, (620,350), (710,390), text="Fade-out", shape=Squaricle, fill="LightBlue",
                                      pushButton="Red", pushText="Black", action=self.fadeout)
        
        Text( self.canvas, 350,420, text="CHOOSE THEMES", font="Arial 24", fill="Black", anchor="c")
        CanvasButton( self.canvas, (200,450), (295,480), text="Last King", shape=Squaricle, fill="LightYellow",
                                      pushButton="Red", pushText="Black", action=self.themeKing)
        CanvasButton( self.canvas, (305,450), (415,480), text="Default Theme", shape=Squaricle, fill="Orange",
                                              pushButton="Red", pushText="DeepBlue", action=self.chooseDefaultTheme )
        CanvasButton( self.canvas, (425,450), (520,480), text="Quest", shape=Squaricle, fill="LightYellow",
                                      pushButton="Red", pushText="Black", action=self.themeQuest)

        CanvasButton( self.canvas, (100,550), (230,590), text="Theme 1", shape=Squaricle, fill="LightYellow",
                                      pushButton="Red", pushText="Black", action=self.theme_01)
        CanvasButton( self.canvas, (250,550), (380,590), text="Theme 2", shape=Squaricle, fill="LightYellow",
                                      pushButton="Red", pushText="Black", action=self.theme_02)
        CanvasButton( self.canvas, (400,550), (530,590), text="Theme 3", shape=Squaricle, fill="LightYellow",
                                      pushButton="Red", pushText="Black", action=self.theme_03)
        CanvasButton( self.canvas, (400,550), (530,590), text="Default Music", shape=Squaricle, fill="LightYellow",
                                      pushButton="Red", pushText="Black", action=self.defaultMusic)
    
        Text( self.canvas, 350,720, text="MISCELANEOUS", font="Arial 24", fill="Black", anchor="c")
        CanvasButton( self.canvas, (200,750), (290,780), text="Doom", shape=Squaricle, fill="Violet",
                                      pushButton="Red", pushText="Violet", action=self.doom)
        CanvasButton( self.canvas, (300,750), (390,780), text="Fantasy", shape=Squaricle, fill="Violet",
                                      pushButton="Red", pushText="Violet", action=self.fantasy)
        CanvasButton( self.canvas, (400,750), (490,780), text="Random", shape=Squaricle, fill="Violet",
                                      pushButton="Red", pushText="Violet", action=self.randomSound)

if __name__ == "__main__":
    testing = testSoundMixer()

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