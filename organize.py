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



def main():
   torrentPath = ".\\Shows"
   dirList=os.listdir(torrentPath)
   
   numShows = len(dirList)
   print "Found %i possible shows" %numShows
   
   for file in dirList:
      if file.endswith(".mp4"):
            print file
            
            m_obj = re.search(r"(S..E..)", file)
            if m_obj:
               delimeter = m_obj.group(1) 
               organize(file, delimeter)        
      else:
         print "bogus - %s" %file   

      
def organize(file, delimeter):
   
   print "We matched "  + file
   
   showName, showExtension = file.split(delimeter)
   print "show name: %s" %showName   
   print "show ext: %s" %showExtension

         
         
            
main()         