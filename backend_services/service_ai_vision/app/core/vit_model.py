# File chuyên trách khởi tạo mô hình ViT-Base (ViT-B/16) và trích xuất vector đa góc nhìn (Multi-View / Viewfinder-Crop)
from __future__ import annotations

from PIL import Image, ImageOps
import torch
from torchvision import models, transforms


def generate_candidate_views(pil_image: Image.Image) -> list[Image.Image]:
    """Tạo các góc cắt thông minh (Multi-Crop & Orientation Correction) từ ảnh gốc:
    - Xử lý EXIF orientation tự động.
    - Trích xuất khung ngắm (Viewfinder Box) trên cả ảnh dọc (portrait 9:20) lẫn ảnh cảm biến ngang (landscape 20:9).
    """
    raw_rgb = pil_image.convert("RGB")
    try:
        img = ImageOps.exif_transpose(pil_image).convert("RGB")
    except Exception:
        img = raw_rgb

    w, h = img.size
    views: list[Image.Image] = [img]

    if w < 64 or h < 64:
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
    if rw > rh * 1.3:
        vf_crop = raw_rgb.crop((int(rw * 0.24), int(rh * 0.15), int(rw * 0.56), int(rh * 0.86)))
        views.append(vf_crop.rotate(270, expand=True))
        vf_tight = raw_rgb.crop((int(rw * 0.27), int(rh * 0.20), int(rw * 0.53), int(rh * 0.80)))
        views.append(vf_tight.rotate(270, expand=True))
        center_box = raw_rgb.crop((int(rw * 0.22), int(rh * 0.12), int(rw * 0.78), int(rh * 0.88)))
        views.append(center_box.rotate(270, expand=True))

    return views


class ViTExtractor:
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Loading ViT-Base on device: {self.device}...")

        weights = models.ViT_B_16_Weights.DEFAULT
        self.vit = models.vit_b_16(weights=weights)
        self.vit.heads = torch.nn.Identity()  # Lấy lớp đặc trưng vector 768 chiều
        self.vit.to(self.device).eval()

        self.transform = transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])

    def extract_vector(self, pil_image) -> list[float]:
        img_tensor = self.transform(pil_image).unsqueeze(0).to(self.device)
        with torch.no_grad():
            vector = self.vit(img_tensor).squeeze(0).cpu().numpy().tolist()
        return vector

    def extract_vectors_batch(self, pil_images: list) -> list[list[float]]:
        if not pil_images:
            return []
        tensors = torch.stack([self.transform(im) for im in pil_images]).to(self.device)
        with torch.no_grad():
            vecs = self.vit(tensors).cpu().numpy()
        return vecs.tolist()
