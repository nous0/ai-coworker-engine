from app.rag.retriever import Retriever

def run_eval():
    retriever = Retriever()
    questions = [
        ("What are the core competencies?", "competencies"),
        ("What is the mission of Gucci?", "desirable"),
        ("What is Gucci known for?", "craftsmanship"),
    ]
    
    hits = 0
    for q, expected_keyword in questions:
        results = retriever.search(q, k=3)
        found = any(expected_keyword.lower() in res.lower() for res in results)
        if found:
            hits += 1
            print(f"HIT: {q}")
        else:
            print(f"MISS: {q}")
            
    print(f"Hits@3: {hits}/{len(questions)}")

if __name__ == "__main__":
    run_eval()
