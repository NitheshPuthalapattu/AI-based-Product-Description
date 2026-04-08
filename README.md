# Auto Product Description Generator

## Overview
This project is a FastAPI-based web service that generates SEO-friendly product descriptions for e-commerce platforms like Amazon and Flipkart. It uses a local LLM (e.g., Ollama) to create high-quality descriptions based on product specifications provided by the user.

## Features
- Accepts detailed product specifications (name, features, price, seller, ratings, reviews, category, target audience, tone, length, keywords, and call-to-action).
- Generates SEO-optimized product descriptions with tone options (formal/casual).
- Provides a user-friendly frontend for input and output display.
- Includes unit tests and performance testing.

## Setup Instructions

1. **Clone the Repository:**
   ```bash
   git clone <repository-url>
   cd Auto_Product_Description_Gen
   ```

2. **Install Dependencies:**
   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Start the LLM Service:**
   Ensure you have Ollama installed and running. Start the service using:
   ```bash
   ollama serve &
   ```

4. **Run the FastAPI Server:**
   ```bash
   uvicorn backend.app:app --reload
   ```

5. **Access the Frontend:**
   Open the `frontend/index.html` file in your browser to use the service.

## API Endpoints

### POST `/api/generateDescription`
- **Description:** Generates an SEO-friendly product description.
- **Request Body:**
  ```json
  {
      "name": "string",
      "features": "string",
      "audience": "string",
      "tone": "formal | casual",
      "max_tokens": 350
  }
  ```
- **Response:**
  ```json
  {
      "product_name": "string",
      "tone": "string",
      "description": "string"
  }
  ```

## Testing

1. **Run Unit Tests:**
   ```bash
   pytest backend/tests
   ```

2. **Run Performance Tests:**
   ```bash
   locust -f backend/tests/performance_test.py
   ```

## Demo
- Use the Swagger UI at `http://localhost:8000/docs` to test the API interactively.
- Input sample product specifications and view the generated description.

## Future Work
- Deploy the service to a cloud platform (e.g., AWS, Azure, or GCP).
- Enhance the LLM prompts for better accuracy and creativity.
- Add more robust error handling and logging.

## License
This project is licensed under the MIT License.
