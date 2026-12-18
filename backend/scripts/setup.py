"""One-time setup: generate tickets, train the classifier, build the vector DB.

Run from backend/: python scripts/setup.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src import classifier, data_gen, vector_store
import seed_orders


def main():
    print("=== Step 0: Write sample orders (for customer verification) ===")
    seed_orders.main()

    print("\n=== Step 1: Generate synthetic tickets ===")
    data_gen.main()

    print("\n=== Step 2: Train classifier (category + priority) ===")
    classifier.train()

    print("\n=== Step 3: Build Chroma vector DB from policy docs ===")
    n = vector_store.build_index()
    print(f"Indexed {n} chunks.")

    print("\nSetup complete. Next steps (from the project root):")
    print("  ollama pull qwen2.5:3b                     (one time; needs Ollama installed)")
    print("  Copy backend/.env.example to backend/.env and set SECRET_KEY and ADMIN_PASSWORD.")
    print("  cd frontend && npm install && npm run build   (build the dashboard)")
    print("  cd backend && python -m uvicorn src.api:app --port 8000   (API + dashboard at http://localhost:8000)")
    print("  For development: cd frontend && npm run dev   (dashboard at http://localhost:5173, /api is proxied)")


if __name__ == "__main__":
    main()
