#####################################################################
#
#  organize.py
#
#  Python script to organize tv show files download via torrent to file
#  them via showname and season
#
#  i.e.  A.Show.I.Watch.S01E03.mkv
#
#  Would be filed into  .../A Show I Watch/Season 1/A.Show.I.Watch.S01E03.mkv
#
#  Logging:
#    - A run that does something (moves, replaces, deletes duplicates) or hits
#      a new problem logs one line per action plus a "Run complete" summary.
#    - An idle run logs a single IDLE line. Consecutive idle runs replace that
#      line instead of adding more, so it shows the latest check time, how many
#      idle checks in a row, and when the idle stretch started.
#    - statusFile tracks files left unprocessed between runs, so a problem
#      with the same file is logged once, not every run.
#    - logFile rotates at LOG_MAX_BYTES, keeping LOG_BACKUPS old copies.
#
######################################################################

import sys, os, logging, logging.handlers, datetime, json, re, shutil, argparse


DEFAULT_CONFIG = os.path.join(os.path.dirname(os.path.realpath(__file__)), "config.json")

LOG_MAX_BYTES = 1_000_000
LOG_BACKUPS = 3
UPGRADE_TAGS = ("REPACK", "PROPER", "1080p")
IDLE_LINE = re.compile(r"^\S+ \S+ IDLE +No new files, (\d+) checks? since (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)")

###################################################################################
# Test the version of python to make sure it's at least the version the script
# was tested on, otherwise there could be unexpected results
if sys.version_info < (3, 8):
    raise Exception("Python 3.8 or later is required.")

logger = logging.getLogger(__name__)

#----------------------------------------------------------------------#
def load_config(configurationFile):
    # Relative paths in the config (baseFolder, logFile, statusFile) are resolved
    # against the config file's own directory, so a test config can live next to
    # its test data. Absolute paths are left as-is.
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

    # statusFile is optional: default to <logFile without extension>.status.json
    if "statusFile" in configDetails:
        configDetails["statusFile"] = os.path.join(configDir, configDetails["statusFile"])
    else:
        configDetails["statusFile"] = os.path.splitext(configDetails["logFile"])[0] + ".status.json"

    return configDetails

#----------------------------------------------------------------------#
class RunResult:
    # Tallies what a run did, and tracks files that could not be processed.

    def __init__(self, knownProblems):
        self.moved = 0
        self.replaced = 0
        self.duplicates = 0
        self.newProblems = 0
        self.knownProblems = knownProblems   # name -> reason, from the last run
        self.unprocessed = {}                # name -> reason, for this run

    def problem(self, name, reason, level=logging.WARNING):
        # Log a problem once. If the same file was already unprocessed last
        # run, keep it on the list but only mention it at DEBUG.
        self.unprocessed[name] = reason
        if name in self.knownProblems:
            logger.debug("Still unprocessed: %s (%s)" %(name, reason))
        else:
            self.newProblems += 1
            logger.log(level, "Unprocessed %s: %s" %(name, reason))

    def changed(self):
        return bool(self.moved or self.replaced or self.duplicates or self.newProblems)

    def summary(self):
        parts = []
        if self.moved:
            parts.append("%d moved" %self.moved)
        if self.replaced:
            parts.append("%d replaced" %self.replaced)
        if self.duplicates:
            parts.append("%d duplicate(s) deleted" %self.duplicates)
        if self.unprocessed:
            parts.append("%d unprocessed" %len(self.unprocessed))
        return ", ".join(parts) if parts else "idle, nothing to process"

#----------------------------------------------------------------------#
def load_status(statusFile):
    try:
        with open(statusFile, "r") as file_ptr:
            return json.load(file_ptr)
    except (OSError, json.JSONDecodeError):
        return {}

def save_status(statusFile, startTime, result):
    status = {
        "lastRun": startTime.strftime("%Y-%m-%d %H:%M:%S"),
        "result": result.summary(),
        "unprocessed": result.unprocessed,
    }
    try:
        with open(statusFile, "w") as file_ptr:
            json.dump(status, file_ptr, indent=4)
            file_ptr.write("\n")
    except OSError as e:
        logger.error("Unable to write status file %s: %s" %(statusFile, e))

#----------------------------------------------------------------------#
def write_idle_line(logFile, now, unprocessed):
    # An idle run leaves one line at the end of the log. If the log already
    # ends with an idle line (the previous run was idle too), that line is
    # replaced rather than appended to, keeping the first idle time and a
    # running count, so a stretch of idle runs is always a single line.
    timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
    checks, since = 1, timestamp

    try:
        with open(logFile, "rb") as file_ptr:
            file_ptr.seek(0, os.SEEK_END)
            size = file_ptr.tell()
            file_ptr.seek(max(0, size - 4096))
            tail = file_ptr.read()
    except FileNotFoundError:
        tail, size = b"", 0

    lastLineStart = tail.rstrip(b"\n").rfind(b"\n") + 1
    lastLine = tail[lastLineStart:].decode("utf-8", "replace")
    match = IDLE_LINE.match(lastLine)
    truncateAt = size
    if match:
        checks = int(match.group(1)) + 1
        since = match.group(2)
        truncateAt = size - (len(tail) - lastLineStart)

    line = "%s IDLE    No new files, %d check%s since %s" %(timestamp, checks, "" if checks == 1 else "s", since)
    if unprocessed:
        line += "; still unprocessed: %s" %", ".join(unprocessed)
    line += "\n"

    try:
        with open(logFile, "ab") as file_ptr:
            file_ptr.truncate(truncateAt)
            file_ptr.write(line.encode("utf-8"))
    except OSError as e:
        sys.stderr.write("Unable to write idle line to %s: %s\n" %(logFile, e))

#----------------------------------------------------------------------#
def setup_logging(logFile, debug):
    # Records are held in memory and only written to logFile at the end of the
    # run if the run was worth logging (see main).
    # delay=True: the file is only opened if something is actually flushed,
    # so write_idle_line can rewrite it safely on idle runs.
    fileHandler = logging.handlers.RotatingFileHandler(logFile, maxBytes=LOG_MAX_BYTES,
                                                       backupCount=LOG_BACKUPS, delay=True)
    fmt = '%(asctime)s %(levelname)-7s %(message)s'
    if debug:
        fmt = '%(asctime)s %(levelname)-7s [%(lineno)-3d] %(message)s'
    fileHandler.setFormatter(logging.Formatter(fmt, datefmt='%Y-%m-%d %H:%M:%S'))

    buffer = logging.handlers.MemoryHandler(capacity=100000, flushLevel=logging.CRITICAL + 1,
                                            target=fileHandler, flushOnClose=False)
    root = logging.getLogger()
    root.addHandler(buffer)
    root.setLevel(logging.DEBUG if debug else logging.INFO)
    return buffer

#----------------------------------------------------------------------#
def main():

    parser = argparse.ArgumentParser(description="File downloaded TV episodes into show/season folders.")
    parser.add_argument("-c", "--config", default=DEFAULT_CONFIG,
                        help="path to config file (default: config.json next to this script)")
    parser.add_argument("-d", "--debug", action="store_true",
                        help="log at DEBUG level, and always write the log even on idle runs")
    args = parser.parse_args()

    startTime = datetime.datetime.now()
    configDetails = load_config(args.config)
    buffer = setup_logging(configDetails["logFile"], args.debug)

    status = load_status(configDetails["statusFile"])
    result = RunResult(status.get("unprocessed", {}))

    torrentFolder = os.path.join(configDetails["baseFolder"], configDetails["torrentFolder"])

    for item in sorted(os.listdir(torrentFolder), key=str.lower):
        process_item(configDetails, torrentFolder, item, result)

    save_status(configDetails["statusFile"], startTime, result)

    fileHandler = buffer.target
    if args.debug or result.changed():
        logger.info("Run complete: %s" %result.summary())
        buffer.flush()
    else:
        buffer.buffer.clear()
        write_idle_line(configDetails["logFile"], startTime, sorted(result.unprocessed))
    buffer.close()
    fileHandler.close()

#----------------------------------------------------------------------#
def process_item(configDetails, torrentFolder, item, result):
    filePath = os.path.join(torrentFolder, item)
    validExtensions = configDetails["validExtensions"]
    subFolder = None

    # Skip Synology metadata folders such as @eaDir
    if "@" in filePath:
        return

    if os.path.isdir(filePath):
        subFolder = filePath
        originalFile = None
        logger.debug("Examining folder: %s" %item)

        for subFolderItem in sorted(os.listdir(subFolder)):
            subFolderFilePath = os.path.join(subFolder, subFolderItem)
            if os.path.isfile(subFolderFilePath) and \
               os.path.splitext(subFolderFilePath)[1] in validExtensions:
                originalFile = subFolderFilePath
            else:
                logger.debug("Ignoring file: %s" %subFolderItem)

        if originalFile is None:
            # Nothing to file yet (e.g. download still in progress). Leave it.
            logger.debug("No video file in folder %s, leaving it alone" %item)
            return

    elif os.path.isfile(filePath):
        fileExtension = os.path.splitext(filePath)[1]

        if fileExtension == "" and os.path.getsize(filePath) > 5000000:
            newFilePath = filePath + ".mkv"
            try:
                os.rename(filePath, newFilePath)
            except OSError as e:
                result.problem(item, "could not add .mkv extension: %s" %e, logging.ERROR)
                return
            logger.info("Renamed   %s -> %s (added .mkv extension)" %(item, os.path.basename(newFilePath)))
            filePath = newFilePath
            fileExtension = ".mkv"

        if fileExtension not in validExtensions:
            logger.debug("Ignoring file: %s" %item)
            return

        originalFile = filePath

    else:
        result.problem(item, "not a regular file or folder", logging.ERROR)
        return

    newFileName = standardize_filename(os.path.basename(originalFile))
    newFile = os.path.join(torrentFolder, newFileName)

    if originalFile != newFile:
        logger.debug("rename: %s to %s" %(originalFile, newFile))
        try:
            os.rename(originalFile, newFile)
        except OSError as e:
            result.problem(item, "could not rename to %s: %s" %(newFileName, e), logging.ERROR)
            return

        if subFolder:
            try:
                shutil.rmtree(subFolder)
            except OSError as e:
                logger.error("Unable to delete folder %s: %s" %(item, e))

    tvShowFolder = determine_show_folder(configDetails, newFileName)
    if not tvShowFolder:
        result.problem(newFileName, "no SxxExx episode tag in name, left in place")
        return

    destinationFolder = os.path.join(configDetails["baseFolder"], tvShowFolder)
    if not os.path.exists(destinationFolder):
        logger.debug("Create folder: %s" %destinationFolder)
        original_umask = os.umask(0)
        try:
            os.makedirs(destinationFolder, 0o755, exist_ok=True)
        except OSError as e:
            result.problem(newFileName, "could not create %s: %s" %(tvShowFolder, e), logging.ERROR)
            return
        finally:
            os.umask(original_umask)

    destinationFile = os.path.join(destinationFolder, newFileName)

    if os.path.exists(destinationFile):
        # If the existing file is being upgraded (repack, proper or higher quality) replace it
        upgrade = [tag for tag in UPGRADE_TAGS if tag in originalFile]
        if upgrade:
            try:
                os.rename(newFile, destinationFile)
            except OSError as e:
                result.problem(newFileName, "could not replace in %s: %s" %(tvShowFolder, e), logging.ERROR)
                return
            result.replaced += 1
            logger.info("Replaced  %s -> %s (%s)" %(newFileName, tvShowFolder, ", ".join(upgrade)))
        else:
            try:
                os.remove(newFile)
            except OSError as e:
                result.problem(newFileName, "already in %s but could not delete download: %s" %(tvShowFolder, e), logging.ERROR)
                return
            result.duplicates += 1
            logger.info("Duplicate %s already in %s, deleted download (was %s)"
                        %(newFileName, tvShowFolder, os.path.basename(originalFile)))
    else:
        try:
            os.rename(newFile, destinationFile)
        except OSError as e:
            result.problem(newFileName, "could not move to %s: %s" %(tvShowFolder, e), logging.ERROR)
            return
        result.moved += 1
        logger.info("Moved     %s -> %s" %(newFileName, tvShowFolder))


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
            logger.debug("No SxxExx tag in: %s" %torrentFileName)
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
