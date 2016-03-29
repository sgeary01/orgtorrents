###############################################
#
#
###############################################

import shutil
import os
   
torrentPath = 'Shows/Bittorrent'   

#################################################################################
#
#   The following LISTS contain shows that could be processed differently
#   depending on the creation of the altshows file for the main script.
#
#   The purpose of creating the files this way is just for organizational
#   and possible future testing purposes/
#
#################################################################################

DEFAULTSHOWS =[]
DEFAULTSHOWS.append("Burn.Notice.S06E01.HDTV.x264-ASAP.mp4")
DEFAULTSHOWS.append("Burn.Notice.S07E10.HDTV.x264-ASAP.mkv")
DEFAULTSHOWS.append("The.100.S07E02.HDTV.x264-ASAP.mp4")
DEFAULTSHOWS.append("The.100.S05E09.HDTV.x24-2HD.mp4")
DEFAULTSHOWS.append("Better.Call.Saul.S02E07.720p.HDTV.x264-AVS.mkv")
DEFAULTSHOWS.append("Mr.Robot.S01E10.HDTV.x264-2HD[rarbg]/Mr.Robot.S01E10.hdtv.x264-2hd.mkv")
##############

ALTSHOWS1 = []
ALTSHOWS1.append("PJ.Masks.S01E16.720p.HDTV.X264-DIMENSION.mp4")
ALTSHOWS1.append("Doc McStuffins.S02E06.720p.HDTV.X264-DIMENSION.mp4")

##############

ALTSHOWS2 = []
ALTSHOWS2.append("Gotham.S02E16.720p.HDTV.X264-DIMENSION.mkv")
ALTSHOWS2.append("Sons.of.Anarchy.S06E08.HDTV.x264-2HD[rarbg]/sons.of.anarchy.s06e08.hdtv.x264-2hd.mp4")

###############

ALL_LISTS =[]
ALL_LISTS.append(DEFAULTSHOWS)
ALL_LISTS.append(ALTSHOWS1)
ALL_LISTS.append(ALTSHOWS2)

####################################
#
####################################
def setup():

    # Clean up previous test runs
    if (os.path.exists('Shows')):
        print("\n Removing Previous Shows directory\n")
        shutil.rmtree('Shows/')
        
    # Cycle through all test shows and create test torrent for processing
    for LIST in ALL_LISTS:
        for show in LIST:
            print("   Processing %s" % show)
            show = os.path.join(torrentPath, show)
            # In case there is a subfolder than create this as well       
            if not os.path.exists(os.path.dirname(show)):
                os.makedirs(os.path.dirname(show))
            
            open(show,'w').close() 
            
####################################

setup()  