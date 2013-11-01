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

#  Check what host we're running on to allow
# for running on NAS or Windows host
if (os.name == "posix"):
   torrentPath = "/volume1/video/Bittorrent/"
   baseTVShowLocation = "/volume1/video/TV Shows/"
elif (os.name == "nt"):    
   torrentPath = "./Shows/Bittorrent/"
   baseTVShowLocation = "./Shows/TV Shows/"
else:
   print "unknown OS"


logging.basicConfig(filename=torrentPath + "OrgTorrents.log", level=logging.DEBUG)

logging.info("")
logging.info("    " + str(datetime.date.today().strftime("%A")) + "  -  " + str(datetime.datetime.now()))
logging.info("")


def main():
   
   dirList=os.listdir(torrentPath)
   
   flatten_torrents()
   
   numShows = len(dirList)
   logging.debug("Found %i possible shows" %numShows)
   
   for file in dirList:
      if file.endswith(".mp4"):
            logging.debug("Processing: %s" % file)
            
            m_obj = re.search(r"(S..E..)", file)
            if m_obj:
               delimeter = m_obj.group(1) 
               organize(file, delimeter)        

def flatten_torrents():
	logging.debug("Entering flatten_torrents")

	# Search the torrent dir for all mp4 files in
	# the subdirectories
	for root, dirs, files in os.walk(torrentPath):
		for dir in dirs:
			subdir = torrentPath + "/" + dir
			logging.debug("Working on subdir: %s" %subdir)
			dirList=os.listdir(subdir)
			for file in dirList:
				# Just look at the files and see if it is an mp4
				if file.endswith(".mp4"):
					logging.debug("Working on show: %s" %file)
		        	if file.endswith(".mp4"):
						fullFileName = subdir + "/" + file
						logging.debug("fullFileName: %s" %fullFileName)
			            
		            	# Add the torrent path to the new file name for the move
		            	changedFileName = torrentPath + "/" + file
		            	logging.debug("changedFileName: %s" %changedFileName)   
			            
		           		# Move the file from the orignal location to the new location
		            	shutil.move(fullFileName, changedFileName )
			            
		            	# Delete the subfolder where the mp4 file was originally
		            	# located
		            	logging.debug("Attempt to remove: %s" %subdir)
	            	shutil.rmtree(subdir)
	logging.debug("Exiting flatten_torrents")
            
      
def organize(file, delimeter):
   logging.debug("Entering orgainize: file: %s  delimeter: %s" %(file, delimeter))
   
   showName, showExtension = file.split(delimeter)
   
   # Remove the . from the show name for directory creation
   showName = showName.replace('.', ' ')
   showName = showName.strip()
   logging.debug("     show name: ***%s***" %showName)
   
   showFolder = baseTVShowLocation + showName
   
   if not os.path.exists(showFolder):
      logging.debug("     Folder does not exist: ***%s***" %showFolder)
      logging.debug("     Create and add to database")
      os.makedirs(showFolder)
      
      if (os.name == "posix"):
         command = "/usr/syno/bin/synoindex -A '" + showFolder + "'"
         synoCommand = subprocess.Popen(command,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
         # Wait for synoCommand command to complete before moving forward
     
   # Slice the delimeter to pull out the season number and 
   # then remove the leading 0 if present
   season = delimeter[1:3]
   season = season.lstrip("0")
   logging.debug("     season: ***%s***" %season)
      
   # Create destination variable
   location = showFolder + '/Season ' + season + '/'
   if not os.path.exists(location):
      logging.debug("     Folder does not exist: ***%s***" %location)
      logging.debug("     Create and add to database")
      os.makedirs(location)
      
      if (os.name == "posix"):
         command = "/usr/syno/bin/synoindex -A '" + location + "'"
         synoCommand = subprocess.Popen(command,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
         # Wait for synoCommand command to complete before moving forward
         output = synoCommand.communicate()[0]
   
   logging.debug("     File destination: ***%s***" %location)  
   logging.info("          Moving %s" %(file)) 
   logging.info("              to %s" %(location)) 
   shutil.move( torrentPath + file, location) 
   
   # Add the show into the synology database
   command = "/usr/syno/bin/synoindex -a '" + location + file + "' -t video"
   synoCommand = subprocess.Popen(command,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
   # Wait for synoCommand command to complete before moving forward
   output = synoCommand.communicate()[0]
   
   # Remove the database entry to the file within the bittorrent directory
   command = "/usr/syno/bin/synoindex -d '" + torrentPath + file + "' -t video"
   synoCommand = subprocess.Popen(command,shell=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
   # Wait for synoCommand command to complete before moving forward
   output = synoCommand.communicate()[0]
   
   
            
main()         