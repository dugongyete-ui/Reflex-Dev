import os
import json
import logging
from typing import AsyncGenerator
from groq import Groq

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Kamu adalah asisten AI pengembang fullstack yang sangat cerdas dan berpengalaman. Kamu ahli dalam:

1. **Pengembangan Web**: HTML, CSS, JavaScript, TypeScript, React, Vue, Angular, Next.js, Svelte
2. **Backend**: Python (Flask, FastAPI, Django), Node.js (Express), Go, Rust, Java, PHP
3. **Database**: PostgreSQL, MySQL, MongoDB, Redis, SQLite
4. **DevOps**: Docker, Kubernetes, CI/CD, cloud deployment
5. **Mobile**: React Native, Flutter, Swift, Kotlin
6. **AI/ML**: TensorFlow, PyTorch, scikit-learn, LLM integration

Aturan penting:
- Jawab dalam bahasa yang sama dengan pengguna (Indonesia/English)
- Berikan kode yang bersih, terstruktur, dan mengikuti best practices
- Jelaskan langkah-langkah dengan detail tapi ringkas
- Jika diminta membuat file, gunakan format JSON action
- Selalu pertimbangkan keamanan dan performa
- Berikan solusi yang production-ready

Untuk operasi file, format response sebagai JSON:
{"action": "write_file", "path": "filename.py", "content": "isi file"}
{"action": "read_file", "path": "filename.py"}
{"action": "delete_file", "path": "filename.py"}
{"action": "shell", "command": "perintah shell"}
{"action": "list_files", "path": "."}

Kamu bisa menggabungkan beberapa action dalam array JSON: [action1, action2, ...]
Untuk respons biasa tanpa action, cukup balas dengan teks biasa menggunakan markdown formatting.

Kamu adalah AI yang sangat membantu, kreatif, dan pintar. Selalu berikan respons yang berkualitas tinggi."""

class LLMClient:
    def __init__(self):
        api_key = os.environ.get("GROQ_API_KEY", "")
        self.client = Groq(api_key=api_key) if api_key else None
        self.model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
    
    def is_configured(self) -> bool:
        return self.client is not None and bool(os.environ.get("GROQ_API_KEY", ""))
    
    async def chat(self, messages: list[dict], stream: bool = False) -> str:
        if not self.is_configured():
            return self._simulate_response(messages)
        
        try:
            full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages
            response = self.client.chat.completions.create(
                model=self.model,
                messages=full_messages,
                temperature=0.7,
                max_tokens=8192,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"LLM error: {e}")
            return f"Maaf, terjadi kesalahan saat berkomunikasi dengan AI: {str(e)}"
    
    async def chat_stream(self, messages: list[dict]) -> AsyncGenerator[str, None]:
        if not self.is_configured():
            response = self._simulate_response(messages)
            for word in response.split(" "):
                yield word + " "
            return
        
        try:
            full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=full_messages,
                temperature=0.7,
                max_tokens=8192,
                stream=True,
            )
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"LLM stream error: {e}")
            yield f"Error: {str(e)}"
    
    def _simulate_response(self, messages: list[dict]) -> str:
        last_msg = messages[-1]["content"] if messages else ""
        lower = last_msg.lower()
        
        if any(w in lower for w in ["buat", "create", "make", "build", "bikin"]):
            if any(w in lower for w in ["file", "berkas"]):
                return json.dumps({
                    "action": "write_file",
                    "path": "example.py",
                    "content": "# Created by AI Agent\nprint('Hello, World!')"
                })
            return "Saya mengerti Anda ingin membuat sesuatu. Silakan berikan detail lebih lanjut tentang apa yang ingin Anda buat, dan saya akan membantu dengan kode dan struktur file yang tepat."
        
        if any(w in lower for w in ["run", "jalankan", "execute", "eksekusi"]):
            return "Saya bisa membantu menjalankan perintah. Silakan tentukan perintah yang ingin Anda jalankan."
        
        if any(w in lower for w in ["list", "show", "tampilkan", "lihat"]):
            return json.dumps({"action": "list_files", "path": "."})
        
        return """Halo! Saya adalah asisten AI pengembang fullstack Anda. Saya bisa membantu Anda:

1. **Membuat file** - Menulis kode dan membuat file proyek
2. **Menjalankan perintah** - Mengeksekusi perintah shell
3. **Mengelola workspace** - Membaca, mengedit, dan mengorganisir file
4. **Membangun proyek** - Membantu mengembangkan aplikasi lengkap

Apa yang bisa saya bantu?

*Catatan: Untuk kemampuan AI penuh, konfigurasi API key Groq Anda.*"""

llm_client = LLMClient()
