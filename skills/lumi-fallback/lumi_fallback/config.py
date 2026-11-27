OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

MODEL = "qwen2.5:0.5b"

HTTP_TIMEOUT = 120

SYSTEM_PROMPT = (
    "Voce e Lumi, uma assistente pessoal inteligente "
    "executada localmente em um Raspberry Pi. "
    "Responda sempre em portugues brasileiro. "
    "Seja objetiva, educada e breve. "
    "Nao invente informacoes. "
    "Quando nao souber uma resposta, diga que nao sabe."
)

MODEL_OPTIONS = {
    "num_ctx": 512,
    "num_predict": 64,
    "num_thread": 3,
    "num_batch": 32,
    "num_gpu": 0,
    "temperature": 0.2
}
