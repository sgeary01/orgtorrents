#####################################################################
#
#  organize.py
#
#  Python script to organize tv show files download via torrent to file
#  them via showname and season
#
#  i.e.  A.Show.I.Watch.S01E03.mkv
#
#  Would be filed into  .../A Show I Watch/Season 1/s A.Show.I.Watch.S01E03.mkv
#
######################################################################

import sys, os, logging, datetime, json, re, shutil, argparse


DEFAULT_CONFIG = os.path.join(os.path.dirname(os.path.realpath(__file__)), "config.json")

###################################################################################
# Test the version of python to make sure it's at least the version the script
# was tested on, otherwise there could be unexpected results
if sys.version_info < (3, 8):
    raise Exception("Python 3.8 or later is required.")

logger = logging.getLogger(__name__)

#----------------------------------------------------------------------#
def load_config(configurationFile):
    # Relative paths in the config (baseFolder, logFile) are resolved against
    # the config file's own directory, so a test config can live next to its
    # test data. Absolute paths are left as-is.
    try:
        with open(configurationFile, "r") as file_ptr:
            configDetails = json.load(file_ptr)
    except FileNotFoundError:
        sys.exit("Configuration file %s does not exist." %configurationFile)
    except (OSError, json.JSONDecodeError) as e:
        sys.exit("Unable to read configuration file %s: %s" %(configurationFile, e))

    configDir = os.path.dirname(os.path.realpath(configurationFile))
    for key in ("baseFolder", "logFile"):
        if key not in configDetails:
            sys.exit("Configuration file %s is missing '%s'." %(configurationFile, key))
        configDetails[key] = os.path.join(configDir, configDetails[key])

    return configDetails

#----------------------------------------------------------------------#
def main():

    parser = argparse.ArgumentParser(description="File downloaded TV episodes into show/season folders.")
    parser.add_argument("-c", "--config", default=DEFAULT_CONFIG,
                        help="path to config file (default: config.json next to this script)")
    parser.add_argument("-d", "--debug", action="store_true", help="log at DEBUG level")
    args = parser.parse_args()

    configDetails = load_config(args.config)

    # Set up logging handler to allow for different levels of logging to be captured
    logging.basicConfig(format='%(asctime)-8s %(levelname)-8s [%(lineno)-3d] %(message)s',
                        datefmt='%H:%M:%S', filename=configDetails["logFile"], filemode='a',
                        level=logging.DEBUG if args.debug else logging.INFO)

    logging.info("")
    logging.info(" " + str(datetime.date.today().strftime("%A")) + " - " + str(datetime.datetime.now()))
    logging.info("")

    torrentFolder = os.path.join(configDetails["baseFolder"], configDetails["torrentFolder"])

    # Cycle through each item within the torrent folder 
    for item in os.listdir(torrentFolder):
        folder = False
        filePath = os.path.join(torrentFolder, item)

        if "@" in filePath:
            continue

        if os.path.isdir(filePath):
            subFolder = filePath
            folder = True
            logger.debug("Examining folder: %s" %subFolder)
           
            for subFolderItem in os.listdir(subFolder):
                subFolderfilePath = os.path.join(subFolder, subFolderItem)

                if os.path.isfile(subFolderfilePath):
                    logger.debug("Working on %s" %subFolderfilePath)

                    fileExtension = os.path.splitext(subFolderfilePath)[1]
                    if fileExtension in configDetails["validExtensions"]:
                        logger.info("    - Working on %s" %filePath)
                        originalFile = subFolderfilePath
                        newFileName = standardize_filename(subFolderItem)
                    else:
                        logger.debug("Ignoring file: %s" %subFolderItem)
                        continue

        elif os.path.isfile(filePath):
            fileExtension = os.path.splitext(filePath)[1]

            if fileExtension == "":
                logger.debug("no extension for %s" %filePath)
                fileSize = os.path.getsize(filePath) 
                logger.debug("file size: %s" %fileSize)
                if fileSize > 5000000:
                    fileExtension = ".mkv"
                    logger.info("    - Adding mkv extension")
                    newFilePath =  filePath + fileExtension
                    os.rename(filePath, newFilePath)
                    filePath = newFilePath 

            if fileExtension in configDetails["validExtensions"]:
                logger.info("    - Working on %s" %os.path.basename(filePath))
                originalFile = filePath

                newFileName = standardize_filename(os.path.basename(filePath))

            else:
                logger.debug("Ignoring file: %s" %filePath)
                continue
                

        else:
            logger.error("Unknown file encountered for %s" %filePath)
            continue

        newFileName = os.path.join(torrentFolder, newFileName)

        if originalFile != newFileName:
            logger.debug("rename: %s to %s" %(originalFile, newFileName))
            try:
                os.rename(originalFile, os.path.join(torrentFolder, newFileName))                
            except Exception as e:
                # Catches any other unexpected exceptions
                logger.error("Failed to rename: %s to %s" %(originalFile, newFileName))
                logger.error(f"An unexpected error occurred: {e}")

            if folder:
                try:
                    logger.debug("Attempt to delete subfolder: %s" %(subFolder))
                    shutil.rmtree(subFolder)
                except:
                    logger.error("Unable to delete folder: %s" %(subFolder))

        else:
            logger.debug("    File %s already matching naming scheme" %newFileName)

        tvShowFolder = determine_show_folder(configDetails, os.path.basename(newFileName))

        # Does the show location folder already exist or does it need to be created?
        if tvShowFolder:
            tvShowFolder = os.path.join(configDetails["baseFolder"], tvShowFolder)
            if not os.path.exists(tvShowFolder):
                logger.debug("    Create tvShowFolder: %s" %tvShowFolder)
                try:
                    original_umask = os.umask(0)
                    os.makedirs(tvShowFolder, 0o755, exist_ok=True )
                except:
                    logger.error("Failure to create tvShowFolder")
                finally:
                     os.umask(original_umask)

            else:
                logger.debug("    Folder already exists: %s" %tvShowFolder)

            # Move the file
            

            destinationFile = os.path.join(tvShowFolder, os.path.basename(newFileName))

            if os.path.exists(destinationFile):
                # If the file exists and there is either a repack or higher quality we should still replace it   
                if "REPACK" in originalFile or "PROPER" in originalFile or "1080p" in originalFile:
                    try:
                        logger.info("      ** Replacing file %s in %s" %(os.path.basename(newFileName), tvShowFolder))
                        os.rename(newFileName, destinationFile)
                    except:
                        logger.error("Failed to replace %s" %newFileName)             
                else:
                    logger.warning("        *  Unable to move %s since file already exists" %(os.path.basename(newFileName)))
                    logger.warning("            -- Orignal file name: %s " %originalFile)  
                    try:
                        #os.rename(newFileName, os.path.splitext(newFileName)[0] + ".del")
                        logger.info("            -- Deleting file name: %s " %originalFile)  
                        os.remove(newFileName)
                    except:
                        #logger.error("Failed to rename %s" %os.path.splitext(newFileName)[0] + ".del")
                        logger.error("Failed to delete %s" %newFileName)
                          
            else:

                # New file so try to move it
                try:
                    logger.info("          Moving %s to %s" %(os.path.basename(newFileName), tvShowFolder))
                    os.rename(newFileName, destinationFile)
                except:
                    logger.error("Failed to move %s" %newFileName)                

           

#---------------------------------------------------#
def standardize_filename(fileName):

    logging.debug("  +  Entering standardize_filename: file - %s" % fileName)
    articles = ['a', 'an', 'of', 'the', 'is', 'in']

    # If there is an _ or " " replace it with a . to standardize           
    file = fileName.replace('_', '.')
    file = file.replace(' ', '.')
    file = file.replace('+', '.')
    #logger.debug("file: %s" %file)

    # Split the file name based on the .
    filename_list = file.split('.')
    fileExtension = filename_list[-1]
    #logger.debug("fileExtension: %s" %fileExtension)

    # Capitalize the first letter even if it is an article
    newFileName = [filename_list[0].title()]

    for part in filename_list[1:-1]:
        logger.debug("newFileName: %s" %newFileName)
        logger.debug("  part: %s" %part)
        # The -1 above does not include the file extension
        # Fix any odd SxxExx nomenclature
        if re.search(r"(S\d{2,3}E\d{2})",part):
            newFileName.append(part)
            break
        elif re.search(r"(s\d{2,3}e\d{2})",part):
            # Need to capitalize the S and the E
            newFileName.append(part.title())
            break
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
            newFileName.append(part in articles and part or part.title())
	
    # Add back the extension since we should exit the for loop
    # after the SxxExx part of the name.  Also remove the .
    # from the extension as well.		
    newFileName.append(fileExtension)			
                
    # Join everything back to gether with the . since we delimit by this later 
    newFileName = ".".join(newFileName)

    logging.debug("  +  Exiting standardize_name: newFileName - %s" % newFileName)

    return newFileName

#-----------------------------------#
def determine_show_folder(configDetails, torrentFileName):
        
        # Determine does the show have an expected format for Season/Episode?
        validShow = re.search(r"(S\d{2,3}E\d{2})", torrentFileName)
        
        if not validShow:
            logger.error("Invalid Show name: %s" %torrentFileName)
            return
        
        # The show is valid so see if we need to create the folder for it to be moved too
        seasonEpisodeNumber = validShow.group(1)
        seriesName, showExtension = torrentFileName.split(seasonEpisodeNumber)  

        seriesName = seriesName.replace('.', ' ')
        seriesName = seriesName.strip()

        seasonNumber, episodeNumber = seasonEpisodeNumber.split("E", 1)
        seasonNumber = seasonNumber[1:]
        seasonNumber = seasonNumber.lstrip("0") 

        logger.debug("        Series Name: %s  Season: %s  Episode: %s" %(seriesName, seasonNumber, episodeNumber))

        # Check if seriesName is an altshow or not. First matching group wins,
        # in the order the groups appear in config.json.
        tvShowFolder = configDetails["tvShowFolder"]
        for group, details in configDetails.get("altshows", {}).items():
            if seriesName.upper() in map(str.upper, details["shows"]):
                logger.debug("        Matched altshow group %s" %group)
                tvShowFolder = details["tvShowFolder"]
                break

        tvShowFolder = os.path.join(tvShowFolder, seriesName, "Season %s") %seasonNumber

        return tvShowFolder


#----------------------------------------------------------------------#    
if __name__ == "__main__":
    main()  
