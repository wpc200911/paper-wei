import os

def load_env_file(filepath):
    """Load .env file manually without external dependencies"""
    env_vars = {}
    if os.path.exists(filepath):
        with open(filepath, 'r') as f:
            for line in f:
                if line.strip() and not line.startswith('#'):
                    key_val = line.strip().split('=', 1)
                    if len(key_val) == 2:
                        env_vars[key_val[0].strip()] = key_val[1].strip().strip('"').strip("'")
    return env_vars

# Load .env variables (assumes .env is in the project root, one level up from src)
env_vars = load_env_file(os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env'))

# Notion Configurations
NOTION_TOKEN = os.environ.get("NOTION_TOKEN", env_vars.get("NOTION_TOKEN", ""))
NOTION_PAGE_ID = os.environ.get("NOTION_PAGE_ID", env_vars.get("NOTION_PAGE_ID", ""))

# App Configurations
ITEMS_PER_FEED = 20
TRANSLATION_LIMIT = 2000
RETMAX_PUBMED = 50

# --- Feeds Configuration ---

BLOGGER_FEEDS = [
    ("Stronger by Science (Nuckols)", "https://www.strongerbyscience.com/feed/"),
    ("Menno Henselmans (Evidence-Based)", "https://mennohenselmans.com/feed/"),
    ("FoundMyFitness (Rhonda Patrick)", "https://www.foundmyfitness.com/feed/rss.xml"),
    ("Mysportscience (Jeukendrup)", "https://www.mysportscience.com/blog-feed.xml"),
    ("Peter Attia (Longevity)", "https://peterattiadrive.libsyn.com/rss"),
    ("Andrew Huberman (Podcast)", "https://feeds.megaphone.fm/hubermanlab"),
    ("Science for Sport", "https://www.scienceforsport.com/feed/"), 
    ("YLMSportScience", "https://ylmsportscience.com/feed/"),
    ("Bryan Johnson (Blueprint)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCnRVL1-HJnXWB_Xi2dAoTcg"),
    ("Jeff Nippard (Science Explained)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCjTp-nBKswYLumqmVeBPwYw"),
    ("Renaissance Periodization (Dr. Mike)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCfQgsKhHjSyRLOp9mnffqVg"),
    ("Andy Galpin (Human Performance)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCe3R2e3zYxWwIhMKV36Qhkw"),
    ("NSCA's Coaching Podcast", "https://feed.podbean.com/nsca/feed.xml"),
    ("JB Morin (Biomechanics)", "https://jb-morin.net/feed/"),
]

INDUSTRY_FEEDS = [
    ("The Quantified Scientist (Verification)", "https://www.youtube.com/feeds/videos.xml?channel_id=UChNWxrTlmh4IRSevon1X93g"),
    ("Marco Altini (HRV/Recovery)", "https://marcoaltini.substack.com/feed"),
    ("Fitbit (Google Blog)", "https://blog.google/products/fitbit/rss/"),
    ("Whoop (Buzzsprout)", "https://feeds.buzzsprout.com/712316.rss"),
    ("Whoop Podcast (Recovery Science)", "https://feeds.buzzsprout.com/230442.rss"),
    ("COROS Stories", "https://coros.com/stories/feed/"),
    ("Apple Newsroom (Health)", "https://www.apple.com/newsroom/rss-feed.rss"),
    ("Garmin Blog", "https://www.garmin.com/en-US/blog/feed/"),
    ("Garmin Health Blog", "https://www.garmin.com/en-US/blog/tag/garmin-health/feed/"),
    ("Oura Ring Blog", "https://ouraring.com/blog/feed/"),
    ("Oura Research Blog", "https://ouraring.com/blog/oura-in-research/feed/"),
    ("Polar Blog", "https://www.polar.com/blog/feed/"),
    ("DC Rainmaker (Wearable Tech)", "https://www.dcrainmaker.com/feed"),
    ("Google Research (Health & Bioscience)", "https://research.google/blog/rss/"),
    ("ScienceDaily (Sports Science)", "https://www.sciencedaily.com/rss/matter_energy/sports_science.xml"),
    ("ACSM News & Blog", "https://www.acsm.org/feeds/acsm-blog"),
    ("Athletech News (Tech)", "https://athletechnews.com/category/tech/feed/"),
    ("SimpliFaster Blog", "https://simplifaster.com/feed/")
]

RSS_FEEDS = {
    "bloggers": BLOGGER_FEEDS,
    "industry": INDUSTRY_FEEDS
}

# --- PubMed Configuration ---

PUBMED_JOURNALS = [
    # Q1
    "British Journal of Sports Medicine",
    "Sports Medicine",
    "Journal of Sport and Health Science",
    "The American Journal of Sports Medicine",
    "Scandinavian Journal of Medicine & Science in Sports",
    "Journal of Orthopaedic & Sports Physical Therapy",
    "Arthroscopy: The Journal of Arthroscopic & Related Surgery",
    "Sports Medicine - Open",
    "Exercise and Sport Sciences Reviews",
    "Knee Surgery, Sports Traumatology, Arthroscopy",
    
    # Q2 / Specialized
    "Journal of Applied Physiology",
    "European Journal of Applied Physiology",
    "Journal of Strength and Conditioning Research",
    "Medicine and Science in Sports and Exercise",
    "Journal of Science and Medicine in Sport",
    "International Journal of Sports Physiology and Performance",
    "Journal of Sports Sciences",
    "Physical Therapy in Sport",
    "Clinical Journal of Sport Medicine",
    "International Journal of Sports Medicine",
    "International Journal of Sport Nutrition and Exercise Metabolism",
    "International Journal of Behavioral Nutrition and Physical Activity",
    "BMC Sports Science, Medicine and Rehabilitation"
]

PUBMED_BLOCKLIST = [
    "rat", "rats", "mouse", "mice", "murine", "animal", "porcine", "cadaver", "cadaveric", "vitro",
    "surgery", "surgical", "reconstruction", "arthroscopy", "arthroplasty", "graft", "implant", "prosthesis",
    "bankart", "remplissage", "labral", "labrum", "meniscus", "meniscal",
    "ligament", "acl", "pcl", "mcl", "lcl", "ucl", "anterior cruciate", "posterior cruciate",
    "rotator cuff", "tendon repair", "suture", "anchor", "fixation",
    "cartilage repair", "cartilage restoration", "osteotomy", "osteochondral",
    "fracture", "dislocation", "instability",
    "cancer", "chemotherapy", "tumor", "metastasis", "oncology",
    "revision", "reoperation", "complication rate", "patient-reported outcome",
    "letter to the editor", "response", "reply", "erratum", "corrigendum"
]
