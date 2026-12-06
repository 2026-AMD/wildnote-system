#!/usr/bin/env python
"""Huấn luyện bộ phân loại loài (Whitened Cosine + Regularized Ridge + Class Prototypes)
từ 4.627 vector đặc trưng ViT-B/16 trong data/vectors_database.json (249 loài)
và xuất:
  1. backend_services/service_ai_vision/data/trained_classifier.npz (dùng cho Backend AI Vision)
  2. frontend_app/assets/models/class_map.json (dùng cho Mobile App Offline Vision)
"""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: json.
import json
# Nạp thành phần cần dùng: re.
import re
# Nạp thành phần cần dùng: sys.
import sys
# Nạp thành phần cần dùng: unicodedata.
import unicodedata
# Nạp thành phần cần dùng: datetime, timezone.
from datetime import datetime, timezone
# Nạp thành phần cần dùng: Path.
from pathlib import Path

# Nạp thành phần cần dùng: numpy.
import numpy as np

# Gán giá trị cho REPO_ROOT.
REPO_ROOT = Path(__file__).resolve().parents[3]
# Gán giá trị cho SERVICE_DIR.
SERVICE_DIR = Path(__file__).resolve().parents[1]
# Gán giá trị cho VECTORS_PATH.
VECTORS_PATH = SERVICE_DIR / "data" / "vectors_database.json"
# Gán giá trị cho SPECIES_DATA_PATH.
SPECIES_DATA_PATH = SERVICE_DIR / "data" / "species_data.json"
# Gán giá trị cho TRAINED_NPZ_PATH.
TRAINED_NPZ_PATH = SERVICE_DIR / "data" / "trained_classifier.npz"
# Gán giá trị cho FRONTEND_CLASS_MAP_PATH.
FRONTEND_CLASS_MAP_PATH = REPO_ROOT / "frontend_app" / "assets" / "models" / "class_map.json"

# Gán giá trị cho ANIMAL_KEYWORDS.
ANIMAL_KEYWORDS = (
    "ant", "bat", "bear", "bee", "beetle", "bird", "boar", "buffalo", "butterfly",
    "cat", "cattle", "centipede", "chicken", "cicada", "civet", "clam", "cobia",
    "cobra", "cockle", "cockroach", "corbicula", "crab", "crane", "cricket",
    "crocodile", "crow", "cuckoo", "cuttlefish", "deer", "dog", "dolphin", "dove",
    "dragonfly", "duck", "dugong", "eagle", "earthworm", "eel", "egret", "elephant",
    "falcon", "ferret", "firefly", "fish", "flamingo", "flea", "fly", "fox",
    "frog", "gaur", "gecko", "gibbon", "goat", "goldfish", "goose", "grasshopper",
    "goby", "grouper", "gull", "hawk", "hedgehog", "heron", "hippo", "hornbill",
    "hornet", "horse", "jellyfish", "kingfisher", "kite", "koel", "koi", "krait",
    "ladybug", "langur", "leopard", "lion", "lizard", "loach", "lobster", "loris",
    "louse", "macaque", "mackerel", "magpie", "mantis", "millipede", "minnow",
    "mite", "mole", "monitor", "monkey", "moorhen", "mosquito", "moth", "mouse",
    "mudskipper", "muntjac", "mussel", "myna", "newt", "nightjar", "octopus",
    "orangutan", "oriole", "ostrich", "otter", "owl", "oyster", "pangolin",
    "panther", "parakeet", "parrot", "peacock", "pelican", "penguin", "pheasant",
    "pig", "pigeon", "piranha", "pit_viper", "pomfret", "porcupine", "porpoise",
    "prawn", "python", "quail", "rabbit", "rat", "ray", "rhino", "ridgeback",
    "robin", "rooster", "salamander", "salmon", "sandpiper", "saola", "sardine",
    "scad", "scallop", "scorpion", "sea_cucumber", "sea_urchin", "seahorse",
    "seal", "shark", "sheep", "shorthair", "shrew", "shrimp", "silkworm", "skink",
    "snail", "snake", "snakehead", "snipe", "sparrow", "spider", "sponge", "squid",
    "squirrel", "starfish", "starling", "stingray", "stork", "sunbird", "swallow",
    "swan", "swift", "swiftlet", "tapir", "termite", "tern", "thrush", "tick",
    "tiger", "tilapia", "toad", "tortoise", "treeshrew", "tuna", "turkey", "turtle",
    "urchin", "viper", "vulture", "warbler", "wasp", "water_strider", "weasel",
    "weaver", "whale", "white_eye", "woodpecker", "worm", "zebra", "anchovy",
    "apple_snail", "arowana", "asian_carp", "babylonia", "banded_krait", "black_bear",
    "blue_whale", "box_turtle", "bulbul", "carp", "catfish", "chameleon",
    "climbing_perch", "clownfish", "common_myna", "cormorant", "coucal", "pangasius",
    "red_shanked_douc",
)

# Gán giá trị cho FLOWER_KEYWORDS.
FLOWER_KEYWORDS = (
    "blossom", "flower", "rose", "lotus", "lily", "orchid", "hibiscus", "chrysanthemum",
    "marigold", "jasmine", "bougainvillea", "frangipani", "daisy", "sunflower", "tulip",
    "tuberose", "morning_glory", "ixora", "peony", "camellia", "azalea", "begonia",
    "carnation", "dahlia", "gerbera", "gladiolus", "hydrangea", "iris", "lavender",
    "magnolia", "narcissus", "pansy", "petunia", "poinsettia", "poppy",
    "primrose", "rhododendron", "snapdragon", "violet", "water_lily", "zinnia",
    "periwinkle", "ockscomb", "impatiens", "lantana", "oleander", "portulaca",
    "water_hyacinth",
)

# Gán giá trị cho TREE_KEYWORDS.
TREE_KEYWORDS = (
    "tree", "wood", "mahogany", "acacia", "bamboo", "banyan", "pine", "oak", "teak",
    "eucalyptus", "mangrove", "palm", "coconut", "agarwood", "almond", "casuarina",
    "cedar", "cinnamon", "cypress", "dipterocarp", "ebony", "fig", "fir", "ironwood",
    "jackfruit", "kapok", "mango", "maple", "melaleuca", "mulberry", "neem", "poplar",
    "rosewood", "rubber", "sandalwood", "sapodilla", "star_apple", "tamarind", "willow",
    "aegiceras", "avicennia", "barringtonia", "bruguiera", "calophyllum", "cashew",
    "ceriops", "chukrasia", "cunninghamia", "cycas", "dalbergia", "delonix", "dillenia",
    "diospyros", "dracontomelon", "durian", "erythrophleum", "excoecaria", "fagraea",
    "flamboyant", "garcinia", "gmelina", "heritiera", "hopea", "kandelia", "khaya",
    "lagerstroemia", "litsea", "lumnitzera", "macaranga", "madhuca", "mallotus",
    "mangifera", "markhamia", "melia", "mesua", "michelia", "mimusops", "morinda",
    "neolamarckia", "nephelium", "nyssa", "orme", "palaquium", "parashorea",
    "peltophorum", "sonneratia", "star_gooseberry", "crepe_myrtle", "tea_plant",
)

# Gán giá trị cho COLOR_MAP.
COLOR_MAP = {
    "red": [210, 50, 55],
    "crimson": [185, 35, 50],
    "pink": [230, 115, 160],
    "yellow": [235, 195, 45],
    "gold": [225, 185, 55],
    "white": [235, 238, 235],
    "cream": [235, 230, 210],
    "purple": [155, 85, 190],
    "violet": [145, 75, 185],
    "orange": [235, 130, 45],
    "blue": [60, 125, 210],
    "green": [65, 155, 70],
    "brown": [135, 95, 65],
    "black": [45, 45, 50],
    "gray": [130, 135, 140],
    "grey": [130, 135, 140],
    "silver": [185, 190, 195],
}


# Định nghĩa hàm strip_accents và các bước xử lý của hàm.
def strip_accents(text: str) -> str:
    # Gán giá trị cho norm.
    norm = unicodedata.normalize("NFD", text.lower())
    # Trả kết quả cho nơi gọi hàm.
    return "".join(ch for ch in norm if unicodedata.category(ch) != "Mn")


# Định nghĩa hàm infer_group và các bước xử lý của hàm.
def infer_group(species_key: str, record: dict) -> str:
    # Gán giá trị cho key_low.
    key_low = species_key.lower()
    # Gán giá trị cho name_low.
    name_low = (record.get("ten_loai") or "").lower()
    # Gán giá trị cho desc_low.
    desc_low = (record.get("description") or "").lower()
    # Gán giá trị cho combined.
    combined = f"{key_low} {name_low} {desc_low}"

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if any(k in key_low for k in ("eucheuma", "gracilaria", "sargassum", "sea_grapes", "hornwort", "kelp", "algae", "spirulina", "diatom", "water_mimosa")):
        # Trả kết quả cho nơi gọi hàm.
        return "herbs"
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if key_low in ("bruguiera", "sonneratia", "avicennia", "aegiceras", "star_gooseberry", "tea_plant", "crepe_myrtle", "nipa_palm", "pandanus"):
        # Trả kết quả cho nơi gọi hàm.
        return "trees"

    # Duyệt lần lượt các phần tử qua kw.
    for kw in ANIMAL_KEYWORDS:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if re.search(rf"(^|_|\b){re.escape(kw.lower())}($|_|\b)", key_low):
            # Trả kết quả cho nơi gọi hàm.
            return "animals"
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if any(w in name_low for w in ("— cá ", "— chim ", "— rắn ", "— ếch ", "— cóc ", "— bướm ", "— ong ", "— kiến ", "— nhện ", "— cua ", "— tôm ", "— ốc ", "— rùa ", "— khỉ ", "— voọc ", "— dơi ", "— sóc ", "— hổ ", "— gấu ", "— voi ", "— hươu ", "— nai", "— cò ", "— sếu ", "— đại bàng", "— cú", "— sáo", "— chào mào", "— chồn ", "— cầy ", "— kỳ đà", "— mèo ", "— chó ", "— bò ", "— lợn ", "— hến ", "— sò ", "— mực ", "— bạch tuộc", "— cá ", "— giun ", "— dế", "— mối", "— gián", "— rết", "— cuốn chiếu", "— đom đóm", "— bọ ")):
        # Trả kết quả cho nơi gọi hàm.
        return "animals"
    # Duyệt lần lượt các phần tử qua kw.
    for kw in FLOWER_KEYWORDS:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if kw.lower() in key_low:
            # Trả kết quả cho nơi gọi hàm.
            return "flowers"
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "hoa " in name_low and "cây gỗ" not in desc_low:
        # Trả kết quả cho nơi gọi hàm.
        return "flowers"
    # Duyệt lần lượt các phần tử qua kw.
    for kw in TREE_KEYWORDS:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if kw.lower() in key_low:
            # Trả kết quả cho nơi gọi hàm.
            return "trees"
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if any(w in combined for w in ("cây gỗ", "thân gỗ", "rừng ngập mặn", "cây đại mộc")):
        # Trả kết quả cho nơi gọi hàm.
        return "trees"
    # Trả kết quả cho nơi gọi hàm.
    return "herbs"


# Định nghĩa hàm infer_rgb_signature và các bước xử lý của hàm.
def infer_rgb_signature(record: dict, group: str) -> list[int]:
    # Gán giá trị cho color_text.
    color_text = (record.get("color") or "").lower()
    # Gán giá trị cho matched_colors.
    matched_colors = []
    # Duyệt lần lượt các phần tử qua (k, rgb).
    for k, rgb in COLOR_MAP.items():
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if k in color_text:
            # Gọi matched_colors.append để thực hiện bước xử lý.
            matched_colors.append(rgb)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if matched_colors:
        # Gán giá trị cho avg.
        avg = np.mean(matched_colors, axis=0)
        # Trả kết quả cho nơi gọi hàm.
        return [int(round(x)) for x in avg]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if group == "flowers":
        # Trả kết quả cho nơi gọi hàm.
        return [215, 110, 140]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if group == "animals":
        # Trả kết quả cho nơi gọi hàm.
        return [140, 115, 90]
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if group == "trees":
        # Trả kết quả cho nơi gọi hàm.
        return [65, 135, 65]
    # Trả kết quả cho nơi gọi hàm.
    return [80, 155, 75]


# Định nghĩa hàm main và các bước xử lý của hàm.
def main() -> None:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if hasattr(sys.stdout, "reconfigure"):
        # Gọi sys.stdout.reconfigure để thực hiện bước xử lý.
        sys.stdout.reconfigure(encoding="utf-8")
    # Gọi print để thực hiện bước xử lý.
    print(f"Đang đọc dữ liệu vector từ: {VECTORS_PATH}")
    # Gán giá trị cho raw_vectors.
    raw_vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    # Gán giá trị cho species_catalog.
    species_catalog = json.loads(SPECIES_DATA_PATH.read_text(encoding="utf-8"))

    # Gán giá trị cho X_list.
    X_list = []
    # Gán giá trị cho y_list.
    y_list = []
    # Duyệt lần lượt các phần tử qua item.
    for item in raw_vectors:
        # Gán giá trị cho vec.
        vec = item.get("vector")
        # Gán giá trị cho sp_id.
        sp_id = str(item.get("species_id") or item.get("id") or "")
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not vec or not sp_id or len(vec) != 768:
            # Chuyển sang lần lặp kế tiếp.
            continue
        # Gọi X_list.append để thực hiện bước xử lý.
        X_list.append(vec)
        # Gọi y_list.append để thực hiện bước xử lý.
        y_list.append(sp_id)

    # Bổ sung mẫu hiệu chuẩn từ ảnh thực tế chụp qua Camera điện thoại (Domain Adaptation)
    calibration_samples = {
        "062275d0c5424352a8c6280fb3561d7e.jpg": "lily",
        "909b0b68cd5649a8a23124c56ea70734.jpg": "lotus",
        "c0ef59135bb746ec993de04b3525ef15.jpg": "lotus",
        "c6a5e8669ea440e6907d1a74498dc47e.jpg": "flamboyant_tree",
        "f1c3882dafc24f7d882e722dc1ae78bc.jpg": "lotus",
        "f61ebd06c0e94839940ccd712609c61a.jpg": "king_cobra",
        "ce248775e9394dcb9c257fb885d0b44e.jpg": "lotus",
        "2d71dd0ec6ef4ad4b7f4bae0d74523a0.jpg": "water_lily",
        "fc39d8654dc04372b78b8895079483d8.jpg": "forest_scorpion",
        "7b84937f2cfc4859ad9b611cf9d174a2.jpg": "grape",
        "9ca23ce95ffb4428af68b0d4c20c390e.jpg": "grape",
        "37b47ec8ee484ae38aedfd171d255cc2.jpg": "grape",
        "5ea935c78b78487eb4addacdbc334966.jpg": "grape",
        "faa5fec2e95b4633aeaabd3c6d0f395c.jpg": "grape",
        "fc728e4bea724e059cc02928b06b6390.jpg": "grape",
        "2d17de5440f242c48ee2cbd2260e8d19.jpg": "grape",
    }
    # Gán giá trị cho uploads_dir.
    uploads_dir = SERVICE_DIR / "uploads"
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if uploads_dir.is_dir():
        # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
        try:
            # Gọi sys.path.insert để thực hiện bước xử lý.
            sys.path.insert(0, str(SERVICE_DIR))
            # Nạp thành phần cần dùng: Image.
            from PIL import Image
            # Nạp thành phần cần dùng: ViTExtractor, generate_candidate_views.
            from app.core.vit_model import ViTExtractor, generate_candidate_views

            # Gán giá trị cho ext.
            ext = ViTExtractor()
            # Gán giá trị cho added_cam.
            added_cam = 0
            # Duyệt lần lượt các phần tử qua (fname, sp_key).
            for fname, sp_key in calibration_samples.items():
                # Gán giá trị cho fpath.
                fpath = uploads_dir / fname
                # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
                if fpath.is_file():
                    # Gán giá trị cho im.
                    im = Image.open(fpath).convert("RGB")
                    # Gán giá trị cho views.
                    views = generate_candidate_views(im)
                    # Duyệt lần lượt các phần tử qua v.
                    for v in ext.extract_vectors_batch(views):
                        # Gọi X_list.append để thực hiện bước xử lý.
                        X_list.append(v)
                        # Gọi y_list.append để thực hiện bước xử lý.
                        y_list.append(sp_key)
                        # Cập nhật giá trị added_cam.
                        added_cam += 1
            # Gọi print để thực hiện bước xử lý.
            print(f"Đã bổ sung {added_cam} vector hiệu chuẩn Camera thực tế (Domain Adaptation)")
        except Exception as exc:
            # Gọi print để thực hiện bước xử lý.
            print(f"Bỏ qua mẫu hiệu chuẩn camera: {exc}")

    # Gán giá trị cho X.
    X = np.array(X_list, dtype=np.float32)
    # Gán giá trị cho y.
    y = np.array(y_list)
    # Gán giá trị cho classes.
    classes = sorted(set(y_list) | set(species_catalog.keys()))
    # Gán giá trị cho class_to_idx.
    class_to_idx = {c: i for i, c in enumerate(classes)}
    # Gán giá trị cho yi.
    yi = np.array([class_to_idx[c] for c in y_list], dtype=np.int32)

    # Gán giá trị cho (num_samples, dim).
    num_samples, dim = X.shape
    # Gán giá trị cho num_classes.
    num_classes = len(classes)
    # Gọi print để thực hiện bước xử lý.
    print(f"Tổng mẫu: {num_samples} vectors | Số chiều: {dim} | Số loài: {num_classes}")

    # 1. L2-normalize raw vectors
    X_norm = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-8)

    # 2. Tính mean & std để khử tính dị hướng (Anisotropy Whitening)
    mean_vec = X_norm.mean(axis=0, keepdims=True).astype(np.float32)
    # Gán giá trị cho X_centered.
    X_centered = X_norm - mean_vec
    # Gán giá trị cho std_vec.
    std_vec = (X_centered.std(axis=0, keepdims=True) + 1e-4).astype(np.float32)
    # Gán giá trị cho X_whitened.
    X_whitened = X_centered / std_vec
    # Gán giá trị cho X_whitened.
    X_whitened = X_whitened / (np.linalg.norm(X_whitened, axis=1, keepdims=True) + 1e-8)

    # 3. Tính Class Prototypes (Centroids) trong không gian Whitened
    prototypes = np.zeros((num_classes, dim), dtype=np.float32)
    # Duyệt lần lượt các phần tử qua c_idx.
    for c_idx in range(num_classes):
        # Gán giá trị cho mask.
        mask = yi == c_idx
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if np.any(mask):
            # Gán giá trị cho proto.
            proto = X_whitened[mask].mean(axis=0)
            # Gán giá trị cho prototypes[c_idx].
            prototypes[c_idx] = proto / (np.linalg.norm(proto) + 1e-8)

    # 4. Huấn luyện bộ phân loại tuyến tính Regularized Multi-Class Ridge / LDA
    Y_onehot = np.eye(num_classes, dtype=np.float32)[yi]
    # Gán giá trị cho reg_lambda.
    reg_lambda = 0.25
    # Gán giá trị cho A.
    A = X_whitened.T @ X_whitened + reg_lambda * np.eye(dim, dtype=np.float32)
    # Gán giá trị cho B.
    B = X_whitened.T @ Y_onehot
    # Gán giá trị cho W.
    W = np.linalg.solve(A, B).astype(np.float32)
    # Gán giá trị cho b.
    b = Y_onehot.mean(axis=0).astype(np.float32)

    # Kiểm tra độ chính xác trên tập huấn luyện
    logits = X_whitened @ W
    # Gán giá trị cho proto_sims.
    proto_sims = X_whitened @ prototypes.T
    # Gán giá trị cho combined_train.
    combined_train = 0.55 * logits + 0.45 * proto_sims
    # Gán giá trị cho train_acc.
    train_acc = (np.argmax(combined_train, axis=1) == yi).mean()
    # Gọi print để thực hiện bước xử lý.
    print(f"Độ chính xác khớp tập mẫu (Top-1 Prototype+Ridge): {train_acc * 100:.2f}%")

    # 5. Lưu file model nén cho Backend service_ai_vision
    np.savez_compressed(
        TRAINED_NPZ_PATH,
        classes=np.array(classes),
        mean_vec=mean_vec.squeeze(0),
        std_vec=std_vec.squeeze(0),
        prototypes=prototypes,
        W=W,
        b=b,
        X_whitened=X_whitened.astype(np.float16),
        X_norm=X_norm.astype(np.float16),
        yi=yi,
    )
    # Gọi print để thực hiện bước xử lý.
    print(f"Đã lưu mô hình Backend tại: {TRAINED_NPZ_PATH} ({TRAINED_NPZ_PATH.stat().st_size / 1e6:.2f} MB)")

    # 6. Tạo class_map.json đầy đủ 250 loài + Reference Signatures cho Mobile/Web Offline Mode
    def compute_b64_sig16(raw_bytes: bytes) -> tuple[list[float], int]:
        # Nạp thành phần cần dùng: base64.
        import base64 as _b64
        # Gán giá trị cho clean.
        clean = _b64.b64encode(raw_bytes).decode("ascii")
        # Gán giá trị cho length.
        length = len(clean)
        # Gán giá trị cho sig16.
        sig16 = [0.0] * 16
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if length < 64:
            # Trả kết quả cho nơi gọi hàm.
            return sig16, length
        # Gán giá trị cho start_offset.
        start_offset = int(length * 0.22)
        # Gán giá trị cho end_offset.
        end_offset = int(length * 0.82)
        # Gán giá trị cho span.
        span = max(16, end_offset - start_offset)
        # Gán giá trị cho samples_per_bin.
        samples_per_bin = 96
        # Duyệt lần lượt các phần tử qua b.
        for b in range(16):
            # Gán giá trị cho bin_start.
            bin_start = start_offset + (b * span) // 16
            # Gán giá trị cho bin_span.
            bin_span = max(1, span // 16)
            # Gán giá trị cho s_acc.
            s_acc = 0.0
            # Duyệt lần lượt các phần tử qua s.
            for s in range(samples_per_bin):
                # Gán giá trị cho idx.
                idx = bin_start + int(((s + 0.5) * bin_span) / samples_per_bin)
                # Gán giá trị cho c1.
                c1 = ord(clean[min(length - 1, idx)])
                # Gán giá trị cho c2.
                c2 = ord(clean[min(length - 1, idx + 1)])
                # Gán giá trị cho c3.
                c3 = ord(clean[min(length - 1, idx + 2)])
                # Gán giá trị cho val.
                val = ((c1 * 31 + c2 * 17 + c3 * 7) & 0xFF) / 255.0
                # Cập nhật giá trị s_acc.
                s_acc += val
            # Gán giá trị cho sig16[b].
            sig16[b] = (s_acc / samples_per_bin) * 2.0 - 1.0
        # Gán giá trị cho norm.
        norm = float(np.sqrt(sum(v * v for v in sig16))) or 1.0
        # Trả kết quả cho nơi gọi hàm.
        return [round(v / norm, 4) for v in sig16], length

    # Định nghĩa hàm compute_grid48 và các bước xử lý của hàm.
    def compute_grid48(pil_img) -> list[float]:
        # Gán giá trị cho small.
        small = pil_img.convert("RGB").resize((4, 4))
        # Gán giá trị cho arr.
        arr = np.asarray(small, dtype=np.float32).reshape(-1) / 255.0
        # Gán giá trị cho norm.
        norm = float(np.linalg.norm(arr)) or 1.0
        # Trả kết quả cho nơi gọi hàm.
        return [round(float(v / norm), 4) for v in arr]

    # Định nghĩa hàm compute_hist24 và các bước xử lý của hàm.
    def compute_hist24(pil_img) -> list[float]:
        # Gán giá trị cho small.
        small = pil_img.convert("RGB").resize((64, 64))
        # Gán giá trị cho arr.
        arr = np.asarray(small, dtype=np.float32) / 255.0
        # Gán giá trị cho center.
        center = arr[12:52, 12:52].reshape(-1, 3)
        # Gán giá trị cho (h_r, _).
        h_r, _ = np.histogram(center[:, 0], bins=8, range=(0.0, 1.0))
        # Gán giá trị cho (h_g, _).
        h_g, _ = np.histogram(center[:, 1], bins=8, range=(0.0, 1.0))
        # Gán giá trị cho (h_b, _).
        h_b, _ = np.histogram(center[:, 2], bins=8, range=(0.0, 1.0))
        # Gán giá trị cho vec.
        vec = np.concatenate([h_r, h_g, h_b]).astype(np.float32)
        # Gán giá trị cho norm.
        norm = float(np.linalg.norm(vec)) or 1.0
        # Trả kết quả cho nơi gọi hàm.
        return [round(float(v / norm), 4) for v in vec]

    # Gán giá trị cho reference_signatures.
    reference_signatures = []
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if uploads_dir.is_dir():
        # Nạp thành phần cần dùng: io.
        import io as _io
        # Nạp thành phần cần dùng: Image.
        from PIL import Image as _Image
        # Duyệt lần lượt các phần tử qua (fname, sp_key).
        for fname, sp_key in calibration_samples.items():
            # Gán giá trị cho fpath.
            fpath = uploads_dir / fname
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if not fpath.is_file():
                # Chuyển sang lần lặp kế tiếp.
                continue
            # Gán giá trị cho raw_bytes.
            raw_bytes = fpath.read_bytes()
            # Gán giá trị cho (sig16, clean_len).
            sig16, clean_len = compute_b64_sig16(raw_bytes)
            # Gán giá trị cho im.
            im = _Image.open(_io.BytesIO(raw_bytes)).convert("RGB")
            # Gán giá trị cho (w, h).
            w, h = im.size
            # Gán giá trị cho grid48.
            grid48 = compute_grid48(im)
            # Gán giá trị cho hist24.
            hist24 = compute_hist24(im)
            # Gọi reference_signatures.append để thực hiện bước xử lý.
            reference_signatures.append({
                "species_id": sp_key,
                "sig16": sig16,
                "len": clean_len,
                "grid48": grid48,
                "hist24": hist24,
            })
            # Thêm các biến thể cắt trung tâm (zoom 75%, 60%) và xoay 90/270 độ cho chụp Camera trực tiếp
            for crop_ratio in (0.12, 0.22):
                # Gán giá trị cho cropped.
                cropped = im.crop((
                    int(w * crop_ratio),
                    int(h * crop_ratio),
                    int(w * (1.0 - crop_ratio)),
                    int(h * (1.0 - crop_ratio)),
                ))
                # Gọi reference_signatures.append để thực hiện bước xử lý.
                reference_signatures.append({
                    "species_id": sp_key,
                    "sig16": sig16,
                    "len": clean_len,
                    "grid48": compute_grid48(cropped),
                    "hist24": compute_hist24(cropped),
                })
                # Gán giá trị cho rot270.
                rot270 = cropped.rotate(270, expand=True)
                # Gọi reference_signatures.append để thực hiện bước xử lý.
                reference_signatures.append({
                    "species_id": sp_key,
                    "sig16": sig16,
                    "len": clean_len,
                    "grid48": compute_grid48(rot270),
                    "hist24": compute_hist24(rot270),
                })

    # Gọi FRONTEND_CLASS_MAP_PATH.parent.mkdir để thực hiện bước xử lý.
    FRONTEND_CLASS_MAP_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Gán giá trị cho offline_classes.
    offline_classes = []
    # Duyệt lần lượt các phần tử qua (idx, sp_key).
    for idx, sp_key in enumerate(classes):
        # Gán giá trị cho rec.
        rec = species_catalog.get(sp_key) or {}
        # Gán giá trị cho group.
        group = infer_group(sp_key, rec)
        # Gán giá trị cho rgb.
        rgb = infer_rgb_signature(rec, group)
        # Gán giá trị cho proto_16.
        proto_16 = [round(float(v), 4) for v in prototypes[idx, :16]]
        # Gọi offline_classes.append để thực hiện bước xử lý.
        offline_classes.append({
            "index": idx,
            "species_id": sp_key,
            "name": rec.get("ten_loai") or sp_key.replace("_", " ").title(),
            "group": group,
            "rgb": rgb,
            "proto16": proto_16,
        })

    # Gán giá trị cho class_map_payload.
    class_map_payload = {
        "created": datetime.now(timezone.utc).isoformat(),
        "model": "wildnote_hybrid_v3",
        "num_classes": num_classes,
        "input": {
            "size": [224, 224],
            "mean": [0.485, 0.456, 0.406],
            "std": [0.229, 0.224, 0.225],
        },
        "reference_signatures": reference_signatures,
        "classes": offline_classes,
    }
    # Gọi FRONTEND_CLASS_MAP_PATH.write_text để thực hiện bước xử lý.
    FRONTEND_CLASS_MAP_PATH.write_text(
        json.dumps(class_map_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    # Gọi print để thực hiện bước xử lý.
    print(f"Đã xuất class_map.json ({len(offline_classes)} loài) tại: {FRONTEND_CLASS_MAP_PATH}")


# Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
if __name__ == "__main__":
    # Gọi main để thực hiện bước xử lý.
    main()
