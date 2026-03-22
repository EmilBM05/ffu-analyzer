# FFU Analyzer

You should already have received:
- the assignment brief by email
- your personal OpenAI API key
- a zipped FFU document set

Requirements: Python 3.12+ and Node 24+.

## Getting Started

1. Put your API key in [`.env`](/ffu-analyzer/.env):

```env
OPENAI_API_KEY=your-key-here
```

2. Unzip the FFU files into [backend/data](/ffu-analyzer/backend/data).
3. Start the backend:

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

4. In a second terminal, start the frontend:

```bash
cd frontend
npm install
npm run dev
```

5. Open `http://localhost:5173`, click `Process FFU`, then start chatting.

--------------------------------------------------------------------------


## Improvements Made

### Source Attribution

Implemented source tracking in chat responses.
The backend now returns which documents were used, and these are displayed in the UI.
This improves transparency and makes it easier to verify answers.

### Improved Retrieval

Implemented a basic retrieval step to filter relevant document content before sending it to the LLM.
This reduces unnecessary context and improves both response quality and latency.

### Reflection

This project was very different from what I’ve worked on before, especially combining backend, frontend, and AI.

I focused on building a clear and working end-to-end solution rather than over-engineering.
If I had more time, I would improve retrieval further using embeddings and ranking.

Overall, I found the project both challenging and enjoyable, and a valuable learning experience.
