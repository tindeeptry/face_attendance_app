import os

BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR   = os.path.join(BASE_DIR, "models")
DATA_DIR    = os.path.join(BASE_DIR, "data")
FACE_DIR    = os.path.join(DATA_DIR, "faces")
EMBED_DIR   = os.path.join(DATA_DIR, "embeddings")
LOG_DIR     = os.path.join(BASE_DIR, "logs")

for _dir in [MODEL_DIR, FACE_DIR, EMBED_DIR, LOG_DIR]:
    os.makedirs(_dir, exist_ok=True)

DLIB_LANDMARK_MODEL = os.path.join(
    MODEL_DIR, "shape_predictor_68_face_landmarks.dat"
)

FACE_DETECTION = {
    "method"         : "dlib",  
    "upsample_times" : 1,       
    "min_face_size"  : 80,      
    "confidence_thresh": 0.70,  
}

OPENCV_FACE_MODEL = os.path.join(MODEL_DIR, "opencv_face_detector_uint8.pb")
OPENCV_FACE_CONFIG = os.path.join(MODEL_DIR, "opencv_face_detector.pbtxt")

FACE_ALIGNMENT = {
    "output_size"    : (112, 112), 
    "eye_ratio_target": 0.38,     
    "use_68_landmarks": True,   
}

ANTI_SPOOFING = {
    "model_path"   : os.path.join(MODEL_DIR, "antispoofing.pkl"),
    "input_size"   : (64, 64),
    "threshold"    : 0.80, 
    "lbp_radius"   : 1,
    "lbp_n_points" : 8,
}

EYE_DETECTION = {
    "ear_threshold"     : 0.25,
    "closed_frames_max" : 20, 
    "blink_required"    : True,
}

ENHANCEMENT = {
    "method"      : "clahe",
    "clahe_clip"  : 2.0,   
    "clahe_grid"  : (8, 8), 
    "gamma_value" : 1.5, 
    "auto_thresh" : {
        "dark_mean"  : 80,
        "bright_mean": 200, 
    },
}

RECOGNITION = {
    "model_path"    : os.path.join(MODEL_DIR, "arcface_r50.onnx"),
    "embed_size"    : 512,
    "distance_metric": "cosine",  
    "threshold"     : 0.40,   
    "unknown_label" : "Unknown",
    "threshold_lbph": 130,
}

CAMERA = {
    "source"     : 0,     
    "width"      : 640,
    "height"     : 480,
    "fps"        : 30,
    "flip"       : True,     
}

ATTENDANCE = {
    "db_path"           : os.path.join(LOG_DIR, "attendance.db"),
    "cooldown_seconds"  : 60,  
    "timezone"          : "Asia/Ho_Chi_Minh",
}

LOCATION = {
    "use_fixed" : True,
    "latitude"  : 16.06186,
    "longitude" : 108.15915,
    "address"   : "Dai hoc su pham Da Nang",
    "city"      : "Da Nang",
}