# Microservice Module: rate_limit.py
# Giới hạn số lần đăng nhập thất bại (in-memory, per-process).
#
# Lưu ý vận hành:
# - Hiện tại service_auth chưa có Redis, nên limiter chạy trong bộ nhớ
#   của từng process. Khi chạy nhiều worker / nhiều instance, hạn chế
#   chỉ mang tính tương đối.
# - Việc thay thế bằng Redis (hoặc slowapi + Redis backend) nên được
#   lên kế hoạch trước khi production.

import threading
import time
from collections import defaultdict


class LoginRateLimiter:
    """Chốt (circuit) tạm thời cho một key khi đăng nhập sai quá nhiều lần."""

    def __init__(
        self,
        max_failures: int = 5,
        window_seconds: int = 900,
    ) -> None:
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self._failures: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> list[float]:
        cutoff = now - self.window_seconds
        stamps = [t for t in self._failures[key] if t > cutoff]
        if not stamps:
            self._failures.pop(key, None)
        else:
            self._failures[key] = stamps
        return stamps

    def remaining_seconds(self, key: str) -> int:
        """Số giây còn lại trước khi key được mở lại (0 nếu đang mở)."""
        with self._lock:
            stamps = self._prune(key, time.time())
            if len(stamps) < self.max_failures:
                return 0
            oldest = min(stamps)
            return max(1, int(self.window_seconds - (time.time() - oldest)))

    def is_blocked(self, key: str) -> bool:
        with self._lock:
            stamps = self._prune(key, time.time())
            return len(stamps) >= self.max_failures

    def record_failure(self, key: str) -> None:
        with self._lock:
            self._failures[key].append(time.time())

    def reset(self, key: str) -> None:
        """Xóa bộ đếm khi đăng nhập thành công."""
        with self._lock:
            self._failures.pop(key, None)


# Limiter dùng chung cho POST /auth/login
login_rate_limiter = LoginRateLimiter()
