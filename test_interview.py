import asyncio
import requests
import json
from pprint import pprint

BASE_URL = "http://localhost:8000"

async def test_full_interview():
    """Test complete interview flow"""
    
    print("=" * 60)
    print("TESTING FULL INTERVIEW FLOW")
    print("=" * 60)
    
    # Step 1: Start Interview
    print("\n Step 1: Starting interview...")
    
    start_payload = {
        "candidate_id": "candidate_123",
        "job_id": "job_456",
        "resume_data": {
            "name": "Alice Johnson",
            "skills": ["Python", "FastAPI", "Docker", "AWS"],
            "experience": "4 years as Backend Engineer",
            "projects": ["Built REST APIs", "Microservices architecture"]
        },
        "job_requirements": {
            "title": "Senior Backend Developer",
            "required_skills": ["Python", "FastAPI", "Docker"],
            "nice_to_have": ["AWS", "Kubernetes"],
            "experience_years": 3
        },
        "recruiter_questions": [
            "What is your notice period?",
            "What is your expected salary?",
            "Are you comfortable with remote work?"
        ]
    }
    
    response = requests.post(
        f"{BASE_URL}/v1/interview/live/start",
        json=start_payload
    )
    
    if response.status_code != 200:
        print(f" Failed to start interview: {response.text}")
        return
    
    data = response.json()
    session_id = data["session_id"]
    
    print(f" Interview started!")
    print(f" Session ID: {session_id}")
    print(f" Total Questions: {data['total_questions']}")
    print(f" First Question: {data['question']}")
    
    # Step 2: Answer questions (simulate 3 answers)
    answers = [
        "I have 30 days notice period and can join after that",
        "My expected salary is 15 LPA based on my experience and skills",
        "Yes, I am comfortable with remote work and have been working remotely for 2 years"
    ]
    
    for i, answer_text in enumerate(answers, 1):
        print(f"\n Step {i+1}: Submitting answer {i}...")
        
        answer_payload = {
            "session_id": session_id,
            "transcript": answer_text
        }
        
        response = requests.post(
            f"{BASE_URL}/v1/interview/live/answer",
            json=answer_payload
        )
        
        if response.status_code != 200:
            print(f"Failed: {response.text}")
            break
        
        data = response.json()
        status = data["status"]
        
        print(f"   Status: {status}")
        
        if status == "complete":
            print(" Interview completed!")
            break
        elif status == "knockout":
            print(" Knockout - Interview ended early")
            break
        else:
            print(f"   Next Question: {data.get('next_question', 'N/A')[:80]}...")
    
    # Step 3: Get Progress
    print(f"\nStep {len(answers)+2}: Checking progress...")
    
    response = requests.get(f"{BASE_URL}/v1/interview/live/{session_id}/progress")
    
    if response.status_code == 200:
        progress = response.json()
        print("Progress:")
        pprint(progress)
    
    # Step 4: Finish Interview
    print(f"\nStep {len(answers)+3}: Finishing interview...")
    
    finish_payload = {"session_id": session_id, "reason": "test_completion"}
    
    response = requests.post(
        f"{BASE_URL}/v1/interview/live/finish",
        json=finish_payload
    )
    
    if response.status_code == 200:
        print("Interview finished!")
        print(f"   {response.json()['message']}")
    
    # Step 5: Get Report (wait a bit for generation)
    print(f"\nStep {len(answers)+4}: Fetching report...")
    print("   (Waiting 5 seconds for report generation...)")
    
    import time
    time.sleep(5)
    
    response = requests.get(f"{BASE_URL}/v1/interview/live/{session_id}/report")
    
    if response.status_code == 200:
        report = response.json()
        print("Report generated!")
        print(f"\n{'='*60}")
        print("INTERVIEW REPORT")
        print(f"{'='*60}")
        print(f"Overall Fit Score: {report['overall_fit_score']}/100")
        print(f"Skills Match: {report['skills_match_score']}/100")
        print(f"Communication: {report['communication_score']}/100")
        print(f"Recommendation: {report['recommendation']}")
        print(f"\nStrengths:")
        for strength in report['strengths']:
            print(f"  ✓ {strength}")
        print(f"\nWeaknesses:")
        for weakness in report['weaknesses']:
            print(f"  ✗ {weakness}")
        if report['red_flags']:
            print(f"\nRed Flags:")
            for flag in report['red_flags']:
                print(f"Warning: {flag}")
        print(f"\nSummary: {report['summary']}")
        print(f"{'='*60}")
    else:
        print(f"Report not ready yet or failed: {response.status_code}")
    
    print("\n" + "=" * 60)
    print("TEST COMPLETE!")
    print("=" * 60)

if __name__ == "__main__":
    # Make sure server is running first!
    print("Make sure the server is running: python -m app.main")
    print("Press Enter when ready...")
    input()
    
    asyncio.run(test_full_interview())