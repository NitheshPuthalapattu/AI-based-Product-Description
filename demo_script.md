# Demo Script for Auto Product Description Generator

## Objective
Demonstrate the functionality of the Auto Product Description Generator, including the backend API, frontend interface, and integration with the local LLM.

## Prerequisites
1. Ensure all dependencies are installed (`pip install -r backend/requirements.txt`).
2. Start the LLM service using `ollama serve &`.
3. Start the FastAPI server using `uvicorn backend.app:app --reload`.

## Steps

### 1. Test the API using Swagger UI
1. Open a browser and navigate to `http://localhost:8000/docs`.
2. Locate the `/api/generateDescription` endpoint.
3. Click on the endpoint and select the `Try it out` button.
4. Enter the following sample payload:
   ```json
   {
       "name": "SmartX 5G",
       "features": "6.5-inch OLED display, Triple-lens camera, 128GB storage, 5G connectivity",
       "audience": "tech enthusiasts",
       "tone": "formal",
       "max_tokens": 350
   }
   ```
5. Click `Execute` and observe the generated description in the response.

### 2. Test the Frontend
1. Open the `frontend/index.html` file in your browser.
2. Fill in the product details in the form, such as:
   - **Product Name:** SmartX 5G
   - **Features:** 6.5-inch OLED display, Triple-lens camera, 128GB storage, 5G connectivity
   - **Price:** 29999
   - **Seller:** TechCorp
   - **Ratings:** 4.5
   - **Reviews:** Great battery, sharp screen
   - **Category:** Electronics
   - **Audience:** Tech enthusiasts
   - **Tone:** Formal
   - **Length:** 350
   - **Keywords:** 5G smartphone, high-resolution camera, long battery
   - **Call to Action:** Order yours now!
3. Click the `Generate Description` button.
4. View the generated description in the output section.

### 3. Run Unit Tests
1. Open a terminal and navigate to the project directory.
2. Run the following command:
   ```bash
   pytest backend/tests
   ```
3. Verify that all tests pass successfully.

### 4. Run Performance Tests
1. Open a terminal and navigate to the project directory.
2. Run the following command:
   ```bash
   locust -f backend/tests/performance_test.py
   ```
3. Open a browser and navigate to `http://localhost:8089`.
4. Configure the number of users and spawn rate, then start the test.
5. Observe the performance metrics (e.g., response time, requests per second).

## Key Points to Highlight
- The simplicity of the API and its interactive documentation.
- The user-friendly frontend for generating product descriptions.
- The quality and SEO-friendliness of the generated descriptions.
- The robustness of the backend, as demonstrated by the test results.

## Q&A
Prepare to answer questions about:
- How the LLM is integrated and how it avoids hallucinations.
- How the service ensures SEO-friendliness.
- Future plans for deployment and scaling.

## Conclusion
Summarize the key features and benefits of the service, and invite questions from the audience.