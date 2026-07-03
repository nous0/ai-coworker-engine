# 🤖 AI Co-worker Engine

AI Co-worker Engine là hệ thống mô phỏng môi trường làm việc thông minh, nơi người dùng có thể tương tác với các nhân vật ảo (NPC) như Giám đốc Nhân sự (CHRO), CEO, hay Quản lý khu vực (Regional Manager). Hệ thống được trang bị bộ nhớ, khả năng suy luận, các công cụ chuyên dụng và cơ chế kiểm soát an toàn (Guardrails) để hỗ trợ quá trình huấn luyện và ra quyết định.

## ✨ Tính năng nổi bật

- **Multi-Persona Simulation**: Hỗ trợ nhiều nhân vật khác nhau với tính cách, mục tiêu và ràng buộc riêng biệt (được định nghĩa qua file YAML).
- **Affinity System**: Hệ thống tự động đánh giá và theo dõi chỉ số "Hảo cảm" (Affinity) dựa trên tương tác của người dùng.
- **Study Plan & Task Tracking**: Tích hợp lộ trình học tập/làm việc (Study Progress) tự động đánh dấu hoàn thành khi người dùng đạt được mục tiêu.
- **Supervisor Agent (Đạo diễn ẩn)**: Theo dõi tiến độ trò chuyện, tự động can thiệp và đưa ra gợi ý (Hint) nếu người dùng bị kẹt hoặc chat lan man quá lâu.
- **Safety Guardrails & Draft Mode**: 
  - Tự động chặn các ngôn từ cá cược, chủ quan (Wagering Language).
  - Kích hoạt chế độ "Bản nháp" (Draft Confirmation) yêu cầu người dùng xác nhận trước khi chốt một kế hoạch hay quyết định quan trọng.
- **AI Tools**:
  - **Prompt Library**: Thư viện mẫu câu chuẩn theo DNA của doanh nghiệp (hỗ trợ đa ngôn ngữ).
  - **A/B Simulator**: Chạy mô phỏng để so sánh hiệu quả giữa các phương án chiến lược.
  - **Portfolio Exporter**: Trích xuất toàn bộ lịch sử trò chuyện và quyết định thành file báo cáo Markdown chuyên nghiệp.
- **RAG (Retrieval-Augmented Generation)**: Truy xuất kiến thức chuyên ngành từ tài liệu nội bộ (ví dụ: cẩm nang nhân sự Gucci).

## 🚀 Hướng dẫn cài đặt (Quickstart)

1. **Cài đặt thư viện dependencies:**
   Sử dụng `uv` để quản lý môi trường:
   ```bash
   uv sync
   ```

2. **Cấu hình biến môi trường:**
   Tạo file `.env` từ file mẫu:
   ```bash
   cp .env.example .env
   ```
   *Lưu ý: Mở file `.env` và thêm khóa `OPENAI_API_KEY` của bạn vào.*

3. **Tạo dữ liệu Vector (FAISS Index):**
   Trước khi chạy ứng dụng lần đầu (hoặc khi có thêm tài liệu mới vào mục `knowledge/`), bạn cần tạo database vector cho tính năng RAG:
   ```bash
   uv run python -m app.rag.index
   ```

4. **Khởi động ứng dụng:**
   Bạn cần chạy đồng thời Backend (API) và Frontend (UI) bằng 2 Terminal khác nhau để tận dụng tính năng Hot-Reload của giao diện:
   
   **Terminal 1 (Chạy Backend API - FastAPI):**
   ```bash
   uv run python main.py
   ```
   *(Server API sẽ chạy ở cổng `http://localhost:8080/docs`)*

   **Terminal 2 (Chạy Frontend UI - Gradio):**
   ```bash
   uv run gradio ui/gradio_app.py
   ```
   *(Giao diện UI sẽ tự động mở ở cổng `http://127.0.0.1:7860` với tính năng tự động cập nhật khi sửa code)*

## 📂 Cấu trúc thư mục

- `main.py`: File khởi chạy API Server chính.
- `app/`: Thư mục lõi chứa logic xử lý:
  - `orchestration/`: Đồ thị xử lý hội thoại (LangGraph), Supervisor, và Guardrails.
  - `personas/`: File cấu hình YAML của các nhân vật.
  - `memory/`: Quản lý Session và lưu trữ CSDL (SQLite).
  - `tools/`: Các công cụ AI (Prompt Library, A/B Simulator...).
  - `models/`: Định nghĩa các cấu trúc dữ liệu Pydantic.
  - `rag/`: Logic truy xuất tài liệu.
- `ui/`: Mã nguồn giao diện người dùng bằng Gradio.
- `docs/`: Chứa các tài liệu thiết kế và kịch bản Test (Test Scripts).
- `knowledge/`: Chứa các tài liệu nguồn (PDF, TXT) dùng cho hệ thống RAG.
- `database/`: Chứa file SQLite lưu trữ lịch sử người dùng.
