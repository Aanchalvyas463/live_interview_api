import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_gemini():
    """Test Gemini provider directly"""
    
    # Import after loading env
    from app.providers.gemini_provider import GeminiProvider
    
    print("=" * 50)
    print("Testing Gemini Provider")
    print("=" * 50)
    
    # Get API key
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print(" ERROR: GEMINI_API_KEY not found in .env file!")
        return
    
    print(f" API Key found: {api_key[:10]}...")
    
    # Create provider
    print("\n Initializing Gemini provider...")
    provider = GeminiProvider(api_key=api_key)
    
    # Test 1: Generate questions
    print("\n Test 1: Generating interview questions...")
    try:
        questions = await provider.generate_questions(
            resume_data={
                "name": "John Doe",
                "skills": ["Python", "FastAPI", "Machine Learning"],
                "experience": "3 years as Backend Developer"
            },
            job_requirements={
                "title": "Senior Backend Developer",
                "required_skills": ["Python", "FastAPI", "Redis"],
                "experience_years": 3
            },
            context="Technical screening interview"
        )
        
        print(f"Generated {len(questions)} questions:")
        for i, q in enumerate(questions, 1):
            print(f"   {i}. {q}")
    
    except Exception as e:
        print(f"Failed: {e}")
        return
    
    # Test 2: Evaluate answer
    print("\n Test 2: Evaluating an answer...")
    try:
        evaluation = await provider.evaluate_answer(
            question="Explain how you would optimize a slow API endpoint?",
            answer="I would use caching with Redis, add database indexing, and implement query optimization",
            expected_skills=["Redis", "Performance Optimization"]
        )
        
        print("Evaluation result:")
        print(f"   Relevance: {evaluation['relevance']}/3")
        print(f"   Depth: {evaluation['depth']}/3")
        print(f"   Clarity: {evaluation['clarity']}/3")
        print(f"   Correctness: {evaluation['correctness']}/3")
        print(f"   Flags: {evaluation.get('flags', [])}")
    
    except Exception as e:
        print(f"Failed: {e}")
        return
    
    print("\n" + "=" * 50)
    print("ALL TESTS PASSED!")
    print("=" * 50)

if __name__ == "__main__":
    asyncio.run(test_gemini())