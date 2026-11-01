# Microservice Module: pgvector_search.py
#File này chứa thuật toán tính toán Cosine Similarity để so khớp vector của ảnh mới với file vectors_database.json:
import numpy as np

def find_best_match(query_vector, database_vectors):
    q_vec = np.array(query_vector)
    best_match_key = None
    highest_similarity = -1.0
    
    for item in database_vectors:
        db_vec = np.array(item["vector"])
        # Công thức tính Cosine Similarity
        similarity = np.dot(q_vec, db_vec) / (np.linalg.norm(q_vec) * np.linalg.norm(db_vec))
        
        if similarity > highest_similarity:
            highest_similarity = similarity
            best_match_key = str(item.get("species_id") or item.get("id"))
            
    return best_match_key, float(highest_similarity)