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

logging.basicConfig(filename="organize.log", level=logging.INFO)

logging.info(str(datetime.datetime.now()))

#  TO DO - add a OS check for path details
#torrentPath = ".\\Shows\\"
#baseTVShowLocation = ".\\Shows\\TV Shows\\"

torrentPath = "/volume1/video/bittorrent/"
baseTVShowLocation = "/volume1/video/TVShows/"


def main():
   
   dirList=os.listdir(torrentPath)
   
   numShows = len(dirList)
   logging.debug("Found %i possible shows" %numShows)
   
   for file in dirList:
      if file.endswith(".mp4"):
            logging.debug("Processing: %s" % file)
            
            m_obj = re.search(r"(S..E..)", file)
            if m_obj:
               delimeter = m_obj.group(1) 
               organize(file, delimeter)        


      
def organize(file, delimeter):
   logging.debug("Entering orgainize: file: %s  delimeter: %s" %(file, delimeter))
   
   showName, showExtension = file.split(delimeter)
   
   # Remove the . from the show name for directory creation
   showName = showName.replace('.', ' ')
   showName = showName.strip()
   logging.debug("     show name: ***%s***" %showName)
     
   # Slice the delimeter to pull out the season number and 
   # then remove the leading 0 if present
   season = delimeter[1:3]
   season = season.lstrip("0")
   logging.debug("     season: ***%s***" %season)
      
   # Create destination variable
   location = baseTVShowLocation + showName + '/Season ' + season
   
   if not os.path.exists(location):
      os.makedirs(location)
   
   logging.debug("     File destination: ***%s***" %location)  
   logging.info("  Moving %s to %s" %(file, location)) 
   #shutil.move( torrentPath + file, location) 
            
main()         