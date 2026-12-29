# DBERT submission checklist

This project was designed from the provided task topic, not an authenticated DBERT assignment rubric. Confirm whether your task accepts Python/Flask instead of Node.js and whether it is an article-only submission, a project submission, or both. Do not pay, enroll, or share private data just to submit this task.

## 1. Finish your evidence

- Run the application with real Redis and verify /health shows connected.
- Capture the uncached request, a fresh cache miss and subsequent cache hit on the local demo.
- Run the full benchmark and graph generator.
- Run the tests and screenshot the actual terminal output.
- Review results/summary.csv and benchmark_report.json. Record your actual system, settings, mean, P95, P99 and database reads.
- Complete docs/article.md, replacing EVERY bracketed placeholder with truthful information. Explain in your own words what you learned and identify assistance used as required.
- Do not reuse reference article figures or claim DBERT production system improvements.

## 2. Create a GitHub repository (if requested)

1. Sign in to your existing GitHub account.
2. Select New repository, name it `redis-api-optimization`, and choose visibility permitted by the assignment. If private, provide reviewer access as instructed; do not publish organization-provided private code.
3. If using the web upload method, create the repository, upload project files and folders including README.md, docs/, templates/, tests/ and results/ (after creating them), then commit. Ensure hidden .gitignore is uploaded and no local database, virtual environment, secrets or credentials are included.
4. Alternatively, if Git is installed, use these commands from the project folder (replace YOUR-USERNAME with your GitHub username; create an empty repository first):

```bash
git init
git add .
git status
git commit -m "Implement and benchmark Redis cache-aside API"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/redis-api-optimization.git
git push -u origin main
```

5. Verify the repository shows the README, application, tests, article, and real results. Copy its repository URL.

## 3. Suggested values for the portal

- Project/article title: **Measuring API Latency with Redis Cache-Aside in Python**
- Category, if requested: Backend Development / System Design / Performance Optimization
- Description: A Flask and SQLite demonstration comparing uncached HTTP requests against warm and cold Redis cache-aside requests. Includes TTL, invalidation, Redis outage fallback, local stampede mitigation, repeatable benchmarking and regression tests.
- GitHub / source code link: your actual repository URL (only if requested).
- Article content: your completed article, with actual results and accurate attribution.
- Attachments: results/comparison.png, screenshots, or project ZIP **only where the portal requests them**.

## 4. Submit

1. Visit https://lms.dbert.in/ and sign in to your existing account.
2. Open the task you were assigned. If this is the “Earn +50 Coins Per Approved Article” activity, look for its article contribution submission form; otherwise use the assigned project's submission form.
3. Enter the requested information from the checklist above. If the activity only requests an article, submit your original article with the repository URL in the body if allowed; the code is supporting evidence.
4. Preview, review links/placeholders and submit through the assigned form.
5. Save the portal's submission confirmation/status for your records.

The public LMS homepage has Sign In, but the authenticated task's exact navigation and fields could not be verified. Use the instructions visible in your own dashboard. If you cannot locate the form, ask your mentor or contact DBERT support via https://dbert.in/about/contact. A screenshot of the task page (without personal or credential details) can be used to identify the exact fields.

**Important:** Follow your course rules on AI-assisted work and accurately disclose assistance. Do not submit benchmark figures you did not measure or claim personal authorship of code you have not reviewed and understood.
