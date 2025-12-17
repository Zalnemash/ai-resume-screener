


# AI Resume Screener (Cloud Computing Project)

## Project Overview
The AI Resume Screener is a serverless cloud-based application built using AWS.
It allows users to upload PDF resumes and automatically analyzes them to detect
the most suitable job category, calculate a match score, and provide feedback
on missing keywords.

The project demonstrates practical usage of AWS cloud services including
storage, serverless computing, APIs, and NoSQL databases.

---

## Architecture Overview

### System Flow
1. The user opens a static website hosted on Amazon S3.
2. The user uploads a PDF resume through the web interface.
3. The frontend requests a presigned upload URL from Amazon API Gateway.
4. The resume is uploaded directly to an Amazon S3 bucket.
5. An S3 event triggers a Lambda function for resume analysis.
6. The Lambda function uses Amazon Textract to extract text from the resume.
7. Keyword-based logic analyzes the resume and determines:
   - Best job category
   - Match score
   - Missing keywords
   - Feedback
8. The analysis results are stored in Amazon DynamoDB.
9. The frontend polls the backend API and displays the results.

---

## AWS Services Used
- **Amazon S3** – Static website hosting and resume storage
- **AWS Lambda** – Backend logic and resume analysis
- **Amazon API Gateway** – REST API for frontend communication
- **Amazon DynamoDB** – Storage of analysis results
- **Amazon Textract** – Text extraction from PDF resumes

---

## Repository Structure

ai-resume-screener/
├── README.md
├── frontend/
│   └── index.html
└── lambda/
├── api_lambda.py
└── resume_analysis_lambda.py


---

## Setup Instructions

### Frontend Setup
1. Create an S3 bucket and enable static website hosting.
2. Upload `frontend/index.html` to the bucket.
3. Make the website publicly accessible.
4. Copy the S3 website URL for demo use.

### Backend API Lambda
1. Create a Lambda function using Python.
2. Paste the code from `api_lambda.py`.
3. Create an API Gateway with:
   - POST `/presign`
   - GET `/result`
4. Enable CORS and deploy the API to a stage (e.g., `prod`).

### Resume Analysis Lambda
1. Create a second Lambda function using Python.
2. Paste the code from `resume_analysis_lambda.py`.
3. Configure an S3 trigger on the resume upload bucket.
4. Grant permissions to use Amazon Textract and DynamoDB.

### DynamoDB Setup
- Table name: `ResumeAnalysis`
- Partition key: `resumeId` (String)

---

## How to Run the Demo
1. Open the S3 static website URL in any browser.
2. Upload a PDF resume.
3. Wait a few seconds for processing.
4. View the job category, match score, and feedback displayed on the page.

---

## Notes
- The system uses keyword-based matching instead of machine learning.
- The project focuses on cloud architecture and serverless design.
- All processing is fully automated and event-driven.

---

## Authors
Cloud Computing Course Project