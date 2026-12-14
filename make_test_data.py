#####################################################################
#
#  make_test_data.py
#
#  Builds a throwaway test tree under ./test_data so organize.py can be
#  exercised without touching the NAS:
#
#    test_data/config.json     copy of config.json with local paths
#    test_data/Bittorrent/...  empty dummy episode files
#
#  Usage:
#    python3 make_test_data.py
#    python3 organize.py --config test_data/config.json
#    cat test_data/organize.log test_data/organize.status.json
#
######################################################################

import json, os, shutil

HERE = os.path.dirname(os.path.realpath(__file__))
TEST_DIR = os.path.join(HERE, "test_data")

# Each entry is a path relative to the torrent folder. A "/" means the
# episode arrives inside its own subfolder.
TEST_FILES = [
    # Default TV Shows folder
    "Burn.Notice.S06E01.HDTV.x264-ASAP.mp4",
    "Burn.Notice.S07E10.HDTV.x264-ASAP.mkv",
    "The.100.S07E02.HDTV.x264-ASAP.mp4",
    "The.100.S05E09.HDTV.x24-2HD.mp4",
    "Better.Call.Saul.S02E07.720p.HDTV.x264-AVS.mkv",
    "Mr.Robot.S01E10.HDTV.x264-2HD[rarbg]/Mr.Robot.S01E10.hdtv.x264-2hd.mkv",
    "downton_abbey.4x07.hdtv_x264-fov.mp4",
    "Gotham.S02E16.720p.HDTV.X264-DIMENSION.mkv",
    "Sons.of.Anarchy.S06E08.HDTV.x264-2HD[rarbg]/sons.of.anarchy.s06e08.hdtv.x264-2hd.mp4",
    # Same episode twice: the REPACK replaces, the plain copy is a duplicate
    "Gotham.S02E16.REPACK.720p.HDTV.X264-DIMENSION.mkv",
    "Burn.Notice.S06E01.WEB.x264-OTHER.mp4",
    # No SxxExx tag: left in place and reported as unprocessed
    "Some.Movie.2024.1080p.WEB.mkv",
    # Folder with no video yet (download in progress): left alone
    "Still.Downloading.S01E01.720p.WEB/Still.Downloading.S01E01.720p.WEB.mkv.part",
    # Alt show groups (must match names in config.json "altshows")
    "The.Walking.Dead.S11E24.1080p.WEB.h264-GOSSIP.mkv",
    "The.Walking.Dead.The.Ones.Who.Live.S01E01.720p.WEB.mkv",
    "Star.Wars.The.Bad.Batch.S03E15.1080p.WEB.mkv",
    "Grantchester.S09E02.720p.HDTV.x264.mkv",
    "Murdoch.Mysteries.S17E05.720p.WEB.mkv",
    "Poldark.2015.S05E08.720p.HDTV.mkv",
    "MasterChef.Junior.S09E03.720p.HDTV.x264.mp4",
    "House.Hunters.S250E01.720p.WEB.mp4",
]


def main():
    if os.path.exists(TEST_DIR):
        print("Removing previous %s" % TEST_DIR)
        shutil.rmtree(TEST_DIR)

    with open(os.path.join(HERE, "config.json")) as f:
        config = json.load(f)

    # Relative paths resolve against test_data/ (see organize.load_config)
    config["baseFolder"] = "."
    config["logFile"] = "organize.log"
    config["statusFile"] = "organize.status.json"

    torrentPath = os.path.join(TEST_DIR, config["torrentFolder"])
    os.makedirs(torrentPath)

    with open(os.path.join(TEST_DIR, "config.json"), "w") as f:
        json.dump(config, f, indent=4)

    for show in TEST_FILES:
        path = os.path.join(torrentPath, show)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").close()
        print("  created %s" % show)

    print("\nRun: python3 organize.py --config test_data/config.json")


if __name__ == "__main__":
    main()
