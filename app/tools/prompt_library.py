import json

# Hardcoded prompt library matching Gucci DNA (Vision, Entrepreneurship, Passion, Trust)
PROMPTS = {
    "headline_job_post": {
        "en": [
            "Join Gucci: Where Vision Meets Entrepreneurship.",
            "Fuel Your Passion. Build Trust. Lead at Gucci.",
            "Crafting the Future of Luxury with Vision and Passion."
        ],
        "vi": [
            "Gia nhập Gucci: Nơi Tầm Nhìn Hội Ngộ Tinh Thần Khởi Nghiệp.",
            "Đam mê dẫn lối. Xây dựng niềm tin. Trở thành nhà lãnh đạo tại Gucci.",
            "Kiến tạo tương lai ngành xa xỉ bằng Tầm nhìn và Đam mê."
        ]
    },
    "disclaimer_public_comms": {
        "en": [
            "This communication reflects our ongoing commitment to trust and transparency.",
            "Our vision is an evolving journey; details are subject to internal review."
        ],
        "vi": [
            "Thông điệp này phản ánh cam kết không ngừng của chúng tôi về sự tin cậy và minh bạch.",
            "Tầm nhìn của chúng tôi là một hành trình phát triển; các chi tiết có thể thay đổi sau đánh giá nội bộ."
        ]
    },
    "tagline_employer_brand": {
        "en": [
            "Gucci Group: Entrepreneurship at Heart, Passion in Soul.",
            "Empowering Visionaries to Build Trust in Luxury."
        ],
        "vi": [
            "Gucci Group: Tinh thần khởi nghiệp trong tim, Đam mê trong tâm hồn.",
            "Trao quyền cho những người có tầm nhìn để xây dựng niềm tin trong ngành xa xỉ."
        ]
    }
}

def get_prompt_suggestions(category: str, language: str = "en") -> str:
    """Returns a list of prompt suggestions based on category and language."""
    if language not in ["en", "vi"]:
        language = "en" # Default
        
    if category not in PROMPTS:
        # Fallback if category not strictly matched
        return json.dumps({
            "error": "Category not found. Available categories: " + ", ".join(PROMPTS.keys())
        })
        
    suggestions = PROMPTS[category][language]
    
    return json.dumps({
        "category": category,
        "language": language,
        "suggestions": suggestions
    })

prompt_library_schema = {
    "type": "function",
    "function": {
        "name": "get_prompt_suggestions",
        "description": "Returns a list of prompt suggestions (headlines, disclaimers, taglines) matching Gucci's brand DNA. Call this when the user asks for suggestions or templates.",
        "parameters": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string", 
                    "enum": ["headline_job_post", "disclaimer_public_comms", "tagline_employer_brand"],
                    "description": "The category of prompts to retrieve."
                },
                "language": {
                    "type": "string",
                    "enum": ["en", "vi"],
                    "description": "The language of the user's input, either 'en' for English or 'vi' for Vietnamese."
                }
            },
            "required": ["category", "language"]
        }
    }
}
