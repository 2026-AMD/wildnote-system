# Microservice Module: pgvector_search.py
#File này chứa thuật toán tính toán Cosine Similarity để so khớp vector của ảnh mới với file vectors_database.json:
import numpy as np

# Định nghĩa hàm find_best_match và các bước xử lý của hàm.
def find_best_match(query_vector, database_vectors):
    # Gán giá trị cho q_vec.
    q_vec = np.array(query_vector)
    # Gán giá trị cho best_match_key.
    best_match_key = None
    # Gán giá trị cho highest_similarity.
    highest_similarity = -1.0
    
    # Duyệt lần lượt các phần tử qua item.
    for item in database_vectors:
        # Gán giá trị cho db_vec.
        db_vec = np.array(item["vector"])
        # Công thức tính Cosine Similarity
        similarity = np.dot(q_vec, db_vec) / (np.linalg.norm(q_vec) * np.linalg.norm(db_vec))
        
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if similarity > highest_similarity:
            # Gán giá trị cho highest_similarity.
            highest_similarity = similarity
            # Gán giá trị cho best_match_key.
            best_match_key = str(item.get("species_id") or item.get("id"))
            
    # Trả kết quả cho nơi gọi hàm.
    return best_match_key, float(highest_similarity)