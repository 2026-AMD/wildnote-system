# File chuyên trách khởi tạo mô hình ViT-Base (ViT-B/16) và trích xuất vector đa góc nhìn (Multi-View / Viewfinder-Crop)
from __future__ import annotations

# Nạp thành phần cần dùng: Image, ImageOps.
from PIL import Image, ImageOps
# Nạp thành phần cần dùng: torch.
import torch
# Nạp thành phần cần dùng: models, transforms.
from torchvision import models, transforms


# Định nghĩa hàm generate_candidate_views và các bước xử lý của hàm.
def generate_candidate_views(pil_image: Image.Image) -> list[Image.Image]:
    """Tạo các góc cắt thông minh (Multi-Crop & Orientation Correction) từ ảnh gốc:
    - Xử lý EXIF orientation tự động.
    - Trích xuất khung ngắm (Viewfinder Box) trên cả ảnh dọc (portrait 9:20) lẫn ảnh cảm biến ngang (landscape 20:9).
    """
    # Gán giá trị cho raw_rgb.
    raw_rgb = pil_image.convert("RGB")
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho img.
        img = ImageOps.exif_transpose(pil_image).convert("RGB")
    except Exception:
        # Gán giá trị cho img.
        img = raw_rgb

    # Gán giá trị cho (w, h).
    w, h = img.size
    # Gán giá trị cho views.
    views: list[Image.Image] = [img]

    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if w < 64 or h < 64:
        # Trả kết quả cho nơi gọi hàm.
        return views

    # 1. Góc cắt trung tâm tiêu chuẩn (loại bỏ 15% rìa xung quanh)
    views.append(
        img.crop((int(w * 0.15), int(h * 0.15), int(w * 0.85), int(h * 0.85)))
    )

    # 2. Nếu ảnh sau EXIF là ảnh dọc (h > w * 1.3, ví dụ 1800x4000 từ điện thoại)
    if h > w * 1.3:
        # Khung ngắm Viewfinder vuông nằm ở nửa trên màn hình (tránh bàn phím/nền phía dưới)
        views.append(
            img.crop((int(w * 0.14), int(h * 0.24), int(w * 0.86), int(h * 0.56)))
        )
        # Khung ngắm thu gọn tập trung sát vào vật thể giữa khung ngắm
        views.append(
            img.crop((int(w * 0.20), int(h * 0.27), int(w * 0.80), int(h * 0.53)))
        )
        # Khung ngắm giữa màn hình
        views.append(
            img.crop((int(w * 0.12), int(h * 0.20), int(w * 0.88), int(h * 0.68)))
        )

    # 3. Nếu ảnh cảm biến gốc là khung ngang (rw > rh * 1.3, ví dụ 4000x1800 khi PIL mở trực tiếp không qua EXIF)
    rw, rh = raw_rgb.size
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if rw > rh * 1.3:
        # Gán giá trị cho vf_crop.
        vf_crop = raw_rgb.crop((int(rw * 0.24), int(rh * 0.15), int(rw * 0.56), int(rh * 0.86)))
        # Gọi views.append để thực hiện bước xử lý.
        views.append(vf_crop.rotate(270, expand=True))
        # Gán giá trị cho vf_tight.
        vf_tight = raw_rgb.crop((int(rw * 0.27), int(rh * 0.20), int(rw * 0.53), int(rh * 0.80)))
        # Gọi views.append để thực hiện bước xử lý.
        views.append(vf_tight.rotate(270, expand=True))
        # Gán giá trị cho center_box.
        center_box = raw_rgb.crop((int(rw * 0.22), int(rh * 0.12), int(rw * 0.78), int(rh * 0.88)))
        # Gọi views.append để thực hiện bước xử lý.
        views.append(center_box.rotate(270, expand=True))

    # Trả kết quả cho nơi gọi hàm.
    return views


# Định nghĩa lớp ViTExtractor để nhóm dữ liệu và hành vi liên quan.
class ViTExtractor:
    # Định nghĩa hàm __init__ và các bước xử lý của hàm.
    def __init__(self):
        # Gán giá trị cho self.device.
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        # Gọi print để thực hiện bước xử lý.
        print(f"Loading ViT-Base on device: {self.device}...")

        # Gán giá trị cho weights.
        weights = models.ViT_B_16_Weights.DEFAULT
        # Gán giá trị cho self.vit.
        self.vit = models.vit_b_16(weights=weights)
        # Gán giá trị cho self.vit.heads.
        self.vit.heads = torch.nn.Identity()  # Lấy lớp đặc trưng vector 768 chiều
        # Gọi self.vit.to(self.device).eval để thực hiện bước xử lý.
        self.vit.to(self.device).eval()

        # Gán giá trị cho self.transform.
        self.transform = transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])

    # Định nghĩa hàm extract_vector và các bước xử lý của hàm.
    def extract_vector(self, pil_image) -> list[float]:
        # Gán giá trị cho img_tensor.
        img_tensor = self.transform(pil_image).unsqueeze(0).to(self.device)
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with torch.no_grad():
            # Gán giá trị cho vector.
            vector = self.vit(img_tensor).squeeze(0).cpu().numpy().tolist()
        # Trả kết quả cho nơi gọi hàm.
        return vector

    # Định nghĩa hàm extract_vectors_batch và các bước xử lý của hàm.
    def extract_vectors_batch(self, pil_images: list) -> list[list[float]]:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not pil_images:
            # Trả kết quả cho nơi gọi hàm.
            return []
        # Gán giá trị cho tensors.
        tensors = torch.stack([self.transform(im) for im in pil_images]).to(self.device)
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with torch.no_grad():
            # Gán giá trị cho vecs.
            vecs = self.vit(tensors).cpu().numpy()
        # Trả kết quả cho nơi gọi hàm.
        return vecs.tolist()
