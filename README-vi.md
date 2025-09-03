# Trình Dịch Hội Thoại Game (sử dụng Gemini, viết bằng Python)

Một công cụ dòng lệnh (CLI) giúp quét các thư mục game, tìm các file hội thoại và dịch chúng bằng Google Gemini API trong khi vẫn giữ nguyên định dạng và cấu trúc file gốc.

> ⚠️ Đây là một dự án mẫu. Bạn có thể mở rộng các trình xử lý (handler) hoặc thêm các định dạng file mới nếu cần.

## Tính năng
- Quét đệ quy một thư mục đầu vào.
- Hỗ trợ nhiều định dạng file: **JSON, XML, CSV, TXT, YAML/YML**.
- Sử dụng heuristic và bộ lọc tùy chọn để chỉ dịch các trường (key) có khả năng là hội thoại.
- Có bộ đệm (cache) để tránh dịch lại các đoạn văn bản giống nhau, giúp tiết kiệm chi phí API.
- Giữ nguyên cấu trúc thư mục gốc trong thư mục output.
- Chế độ `dry-run` để xem trước kế hoạch dịch mà không ghi file.
- Hỗ trợ từ điển (glossary) để đảm bảo dịch nhất quán các thuật ngữ riêng.

## Yêu cầu
- Python 3.11+
- Một hoặc nhiều khóa API của Google Gemini.

### Cài đặt
1.  **Clone repository và di chuyển vào thư mục dự án.**
2.  **Tạo và kích hoạt môi trường ảo:**
    ```bash
    python -m venv .venv
    # Trên Windows
    .venv\Scripts\activate
    # Trên macOS/Linux
    source .venv/bin/activate
    ```
3.  **Cài đặt các thư viện cần thiết:**
    ```bash
    pip install -r requirements.txt
    ```
4.  **Cấu hình API key của bạn:**
    -   Sao chép file `.env.example` thành một file mới tên là `.env`.
    -   Mở file `.env` và cấu hình khóa API Google Gemini:
    ```bash
    # Một khóa (tương thích ngược)
    GEMINI_API_KEY="YOUR_API_KEY_HERE"

    # Hoặc nhiều khóa (ngăn cách bằng dấu phẩy/chấm phẩy/xuống dòng)
    GEMINI_API_KEYS="key1,key2;key3\nkey4"
    ```
    Ứng dụng sẽ tự động xoay vòng giữa các khóa khi gặp lỗi 429/quota. Nếu tất cả khóa đều hết quota, quá trình dịch sẽ dừng.

### Hành vi khi hết quota
- Ứng dụng xoay vòng qua các API key trong `GEMINI_API_KEYS` (và `GEMINI_API_KEY` nếu có).
- Nếu mọi key đều trả về lỗi 429/quota, ứng dụng sẽ hủy các tác vụ còn lại và dừng, in cảnh báo để bạn thêm key mới hoặc thử lại sau.

### Bắt đầu nhanh
Để dịch tất cả các file được hỗ trợ trong thư mục `demo` sang tiếng Việt:
```bash
python main.py --input ./demo --lang vi
```
Các file đã dịch sẽ xuất hiện trong thư mục `./translated_output/demo/`.

### Các tham số dòng lệnh
-   `--input <đường dẫn>`: (Bắt buộc) Đường dẫn đến thư mục chứa file cần dịch.
-   `--output <đường dẫn>`: Đường dẫn đến thư mục lưu kết quả. (Mặc định: `./translated_output`)
-   `--lang <mã ngôn ngữ>`: (Bắt buộc) Mã ngôn ngữ đích (ví dụ: `vi`, `en`, `ja`).
-   `--format <định dạng>`: Ép dịch theo một định dạng cụ thể. (Mặc định: `auto`). Lựa chọn: `auto`, `json`, `xml`, `csv`, `txt`, `yaml`, `yml`.
-   `--mode <chế độ>`: `all` để dịch tất cả các chuỗi, hoặc `dialog` để dùng heuristic cho các key có vẻ là hội thoại. (Mặc định: `all`).
-   `--include-keys <regex>`: Biểu thức chính quy (regex) cho các tên key cần dịch (dùng cho JSON/XML).
-   `--exclude-keys <regex>`: Biểu thức chính quy cho các tên key cần loại trừ (dùng cho JSON/XML).
-   `--csv-cols <chỉ mục>`: Các chỉ mục cột cần dịch trong file CSV, cách nhau bởi dấu phẩy (ví dụ: `"0,2"`).
-   `--glossary <đường dẫn>`: Đường dẫn đến file từ điển JSON hoặc YAML để dịch thuật ngữ nhất quán.
-   `--dry-run`: Xem trước kế hoạch dịch, không ghi ra file.
-   `--no-cache`: Tắt bộ đệm dịch.

### Lưu ý về định dạng Ruby Marshal (`.rvdata2`, `.rxdata`)
Hỗ trợ các định dạng này phụ thuộc vào backend Ruby Marshal. Bạn có thể cài đặt MỘT trong hai lựa chọn sau:
```bash
# Tùy chọn 1: C extension, nhanh hơn (nếu hệ thống hỗ trợ)
pip install rmarshal

# Tùy chọn 2: Pure Python
pip install ruby-marshal
```
Chương trình sẽ tự động phát hiện và sử dụng backend nào có sẵn. Nếu không có backend nào được cài, các định dạng này sẽ bị vô hiệu hóa tự động và được bỏ qua.

## Cấu trúc dự án
```
game-dialogue-translator/
├─ main.py
├─ ai_translator.py
├─ requirements.txt
├─ .env.example
├─ file_handlers/
│  ├─ json_handler.py
│  ├─ xml_handler.py
│  ├─ csv_handler.py
│  ├─ txt_handler.py
│  ├─ yaml_handler.py
│  └─ ruby_marshal_handler.py
├─ utils/
│  ├─ fs.py
│  ├─ cache.py
│  └─ detect_encoding.py
└─ demo/
   └─ sample_dialog.json
```

## Giấy phép
MIT
