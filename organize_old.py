#####################################################################
#
#  organize.py
#
#  Python script to organize tv show files download via torrent to file
#  them via showname and season
#
#  i.e.  A.Show.I.Watch.S01E03.mp4
#
#  Would be filed into  .../A Show I Watch/Season 1/s A.Show.I.Watch.S01E03.mp4
#
######################################################################

import os
import re
import shutil
import logging
import datetime
import subprocess
import time
import sys

#########################################################################
#   If the altshows.py file exists source that file.  This file contains
#   the names of shows and the path that these shows should be organzied
#   into vs the default location
#
#   This file should be in the form of:
#
#   # Alternate shows and paths 2
#   ALT1SHOWS = []
#   ALT1SHOWS.append("/volume1/video/alt_path/TV Shows/")
#   ALT1SHOWS.append("./Shows/alt_path/TV Shows/")
#   ALT1SHOWS.append("SHOW_1")
#   ALT1SHOWS.append("SHOW_2")
#
#   # Alternate shows and paths 2
#   ALT2SHOWS = []
#   ALT2SHOWS.append("/volume1/video/alt_path2/TV Shows/")
#   ALT2SHOWS.append("./Shows/alt_path2/TV Shows/")
#   ALT2SHOWS.append("SHOW_3")
#   ALT2SHOWS.append("SHOW_4")
#
#   ALT_LISTS =[]
#   ALT_LISTS.append(ALT1SHOWS)
#   ALT_LISTS.append(ALT2SHOWS)
#
########################################################################

#  Check what host we're running on to allow
# for running on NAS or Windows host

if (os.name == "posix"):
   torrentPath = "/volume1/video/Bittorrent/"
   baseTVShowLocation = "/volume1/video/TV Shows/"
elif (os.name == "nt"):    
   torrentPath = "C:/Shows/Bittorrent/"
   baseTVShowLocation = "C:/Shows/TV Shows/"
else:
   print("unknown OS")
   sys.exit()

logging.basicConfig(filename=torrentPath + "OrgTorrents.log", level=logging.DEBUG)

logging.info("")
logging.info("    " + str(datetime.date.today().strftime("%A")) + "  -  " + str(datetime.datetime.now()))
logging.info("")

altshowsList = os.path.join(os.path.dirname(os.path.realpath(sys.argv[0])), "altshows.py")

if os.path.exists(altshowsList):
   altshows = 1
   #execfile(altshowsList)
   exec(open(altshowsList).read())
   logging.debug("  List containing alternate show locations found")
   logging.debug("  ")
   logging.debug("     %s loaded", altshowsList)
else:
   altshows = 0

# Create a list of file extension for processing

EXTENSIONS = []
EXTENSIONS.append(".mp4")
EXTENSIONS.append(".m4v")
EXTENSIONS.append(".mkv")


##########################################################

def main():

   flatten_torrents()   

   dirList=os.listdir(torrentPath)

   numShows = len(dirList)
   logging.debug("   Found %i possible shows" %numShows)
   
   for file in dirList:
      logging.debug("  ")
      logging.debug("  =========================================================")
      logging.debug("  ")
      logging.debug("  ---> File Found: %s" % file)
      if os.path.splitext(file)[1] in EXTENSIONS:
         logging.info(" ")
         logging.info("   ---> %s will be processed" % file)
            
         file = standardize_name(file)
         m_obj = re.search(r"(S\d{2,3}E\d{2})", file)
         if m_obj:
            delimeter = m_obj.group(1) 
            organize(file, delimeter)        
            
##########################################################

def flatten_torrents():
   logging.debug(" ****  Entering flatten_torrents")

   # Search the torrent dir for all expected video files in
   # the subdirectories
   for root, dirs, files in os.walk(torrentPath):
      for dir in dirs:

         if "@" in dir:
            continue
         
         subdir = torrentPath + dir
         logging.debug("  ")
         logging.debug(" ----> Working on subdir: %s  --" %subdir)
         dirList=os.listdir(subdir)
         for file in dirList:
            logging.debug("          File Name: %s" %file)
            
            # Just look at the files and see if it is an file of interest
            if os.path.splitext(file)[1] in EXTENSIONS:
               logging.debug("            File Extension %s in list of EXTENSIONS" %os.path.splitext(file)[1])
               logging.debug("            Working on show: %s" %file)
               fullFileName = subdir + "/" + file
               logging.debug("            fullFileName: %s" %fullFileName)
           
               # Add the torrent path to the new file name for the move
               changedFileName = torrentPath + "/" + file
               logging.debug("            changedFileName: %s" %changedFileName)   
		            		
               if (os.name == "posix"):
                  print("delete it")
                  # Remove the database entry to the file within the bittorrent directory
                  command = "/usr/syno/bin/synoindex -d " + fullFileName + " -t video"
                  synoCommand = subprocess.Popen(command,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
                  # Wait for synoCommand command to complete before moving forward
                  output = synoCommand.communicate()[0]
               print(fullFileName)
               # Move the file from the orignal location to the new location
               shutil.move(fullFileName, changedFileName)
			            
         # Delete the subfolder where the file was originally
         # located
         logging.debug("            Attempt to remove: %s" %subdir)
         shutil.rmtree(subdir)
	            	
         if (os.name == "posix"):
            # Remove the database entry to the file within the bittorrent directory
            command = "/usr/syno/bin/synoindex -D " + subdir + " -t video"
            logging.debug("DLNA Command to remove: %s" %command)
            synoCommand = subprocess.Popen(command,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            # Wait for synoCommand command to complete before moving forward
            output = synoCommand.communicate()[0]
	            	
	            	
   logging.debug(" ***   Exiting flatten_torrents")
   logging.debug(" ")
   
##########################################################

def standardize_name(origFileName):
   logging.debug("  ")
   logging.debug("    +---+  Entering standardize_name: file - %s" % origFileName)
   articles = ['a', 'an', 'of', 'the', 'is', 'in']
	
   # If there is an _ replace it with a . to standardize           
   file = origFileName.replace('_', '.')
	
   # Split the file name based on the .
   filename_list = file.split('.')
	
   # Capitalize the first letter even if it is an article
   newFileName = [filename_list[0].title()]
   last_item = newFileName[0]
	
   for part in filename_list[1:-1]:
      # The -1 above does not include the file extension
      # Fix any odd SxxExx nomenclature
      if re.search(r"(S\d{2,3}E\d{2})",part):
         newFileName.append(part)
         break
      elif re.search(r"(s\d{2,3}e\d{2})",part):
         # Need to capitalize the S and the E
         newFileName.append(part.title())
         break
         #print("     Now Part of File Name is - %s" % part)
      elif re.search (r"(^\d{3}$)",part):
         if (part == "100"):
            logging.debug("     Exception case for show The 100")
            newFileName.append(part)
         else:
             # We have to make an assumption here that this is 
             # series that has not run 10 or more years
             season = "0" + part[0]
             episode = part[-2:]
             newFileName.append("S" + season + "E" + episode)
             break
      elif re.search (r"(\dx\d\d)",part):
         # i.e downton_abbey.4x07.hdtv_x264-fov.mp4
         # We have to make an assumption here that this is 
         # series that has not run 10 or more years
         season,episode = part.split("x")
         newFileName.append("S0" + season + "E" + episode)
         break
	   
      else:
         # Capitalize the first letter of each work in show
         # title unless it is an article of speech
         if (last_item == "Scandal") :
            newFileName.append(part.upper())
         else:
            newFileName.append(part in articles and part or part.title())
				
      last_item = part	
			
	
   # Add back the extension since we should exit the for loop
   # after the SxxExx part of the name.  Also remove the .
   # from the extension as well.		
   newFileName.append((os.path.splitext(file)[1]).strip("."))			
			  
   # Join everything back to gether with the . since we delimit
   # by this later 
   
   newFileName = ".".join(newFileName)

   qualifiedOrigFileName = torrentPath + "/" + origFileName 
   qualifiedNewFileName = torrentPath + "/" + newFileName

   os.rename(qualifiedOrigFileName, qualifiedNewFileName)

   if (os.name == "posix"):
      # Remove the database entry to the file within the bittorrent directory
      command = "/usr/syno/bin/synoindex -d '" + torrentPath + file + "' -t video"
      synoCommand = subprocess.Popen(command,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
      # Wait for synoCommand command to complete before moving forward
      output = synoCommand.communicate()[0]	

   logging.debug("    +---+  Exiting standardize_name: newFileName - %s" % newFileName)

   return newFileName
	
      
##########################################################

def organize(file, delimeter):
   logging.debug("  ")
   logging.debug(" ------>  Entering orgainize: file: %s  delimeter: %s" %(file, delimeter))
   
   showName, showExtension = file.split(delimeter)
   
   # Remove the . from the show name for directory creation
   showName = showName.replace('.', ' ')
   showName = showName.strip()
   logging.debug("            showName: --> %s" %showName)
   
   TVShowLocation = baseTVShowLocation   
   
   # If the altshows.py file was present than each show needs to be checked
   # against the shows in those lists
   if altshows:
        logging.debug("  ")
        logging.debug("            Compare showName vs shows in ALT_LIST")
        for LIST in ALT_LISTS:
            # Standardize the file name and the list names all to CAPS
            # for comparison and change the location where the file
            # will be moved too if there is a match.
            if showName.upper() in map(str.upper, LIST):
                if (os.name == "posix"):
                    TVShowLocation =  LIST[0]
                    logging.debug("  !!! -->  TVShowLocation Changed To:  %s" %TVShowLocation) 
                elif (os.name =="nt"):
                    TVShowLocation =  LIST[1]
                    logging.debug("  !!! -->  TVShowLocation Changed To:  %s" %TVShowLocation)
            
   
   # Set the show folder to the correct location.                 
   showFolder = os.path.join(TVShowLocation, showName)                    
      
   if not os.path.exists(showFolder):
      logging.debug(" ")
      logging.debug("            Show Folder does not exist:")
      logging.debug("                  Creating Show Folder: +--> %s" %showFolder)
      os.makedirs(showFolder)
      
      if (os.name == "posix"):
         command = "/usr/syno/bin/synoindex -A '" + showFolder + "'"
         synoCommand = subprocess.Popen(command,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
         # Wait for synoCommand command to complete before moving forward
     
   # Slice the delimeter to pull out the season number and 
   # then remove the leading 0 if present
   season = delimeter.split("E", 1)[0]
   season = season[1:]
   season = season.lstrip("0")

   logging.debug(" ")
   logging.debug("            Show Season: --> %s" %season)

      
   # Create destination variable
   location = showFolder + '/Season ' + season + '/'
   if not os.path.exists(location):
      logging.debug("            Season Folder does not exist:")
      logging.debug("                Creating Season Folder: +--> %s" %location)
      os.makedirs(location)
      
      if (os.name == "posix"):
         command = "/usr/syno/bin/synoindex -A '" + location + "'"
         synoCommand = subprocess.Popen(command,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
         # Wait for synoCommand command to complete before moving forward
         output = synoCommand.communicate()[0]
         
   if os.path.exists(location + file):
      logging.debug(" ")
      logging.info("   !!!!!   File %s already exists" %(file)) 
      logging.info("               at %s" %(location)) 
      logging.info("               Manually move this file if desired") 
   else:
      logging.debug(" ")
      logging.debug("          File destination: +-> %s" %location)
      logging.debug(" ")  
      logging.info("           %s is being moved to" %(file)) 
      logging.info("               to %s" %(location)) 
      shutil.move( torrentPath + file, location) 
   
   if (os.name == "posix"):
	   # Add the show into the synology database
	   command = "/usr/syno/bin/synoindex -a '" + location + file + "' -t video"
	   synoCommand = subprocess.Popen(command,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
	   # Wait for synoCommand command to complete before moving forward
	   output = synoCommand.communicate()[0]
   

##########################################################
   
   
            
main()         
