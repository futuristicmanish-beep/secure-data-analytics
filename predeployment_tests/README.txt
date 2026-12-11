SECURE DATA ANALYTICS - PRE-DEPLOYMENT TEST PACK

IMPORTANT
- This is a separate test project. It does not replace or edit your application files.
- Run the Streamlit application first and keep it running.
- Default test URL: http://127.0.0.1:8501
- The tests make no changes to your source code or database.
- Use a dedicated test account and test data only.

INSTALL
1. Open Command Prompt.
2. cd /d C:\Users\futur\Desktop\secure_data_analytics\predeployment_tests
3. npm install
4. npx playwright install chromium

RUN WEBSITE
In a second Command Prompt:
cd /d C:\Users\futur\Desktop\secure_data_analytics
venv\Scripts\activate
streamlit run app.py

RUN TESTS
In the testing folder:
npm test
npm run test:headed
npm run test:ui
npm run report

AUTHENTICATION TEST
The login test is skipped unless credentials are provided as environment variables.
In Command Prompt, set them for the current terminal:
set TEST_USER_EMAIL=your_test_account_email
set TEST_USER_PASSWORD=your_test_account_password
set LOGIN_EMAIL_LABEL=Email
set LOGIN_PASSWORD_LABEL=Password
set LOGIN_BUTTON_NAME=Login
npm test

If your login fields use different accessible labels or button text, change the three label variables to match the visible app labels. Do not put credentials in source files or commit them to Git.

DATABASE CHECK
From the project root, with the virtual environment activated:
python predeployment_tests\scripts\db_check.py

This check imports database.mongo_db.get_database and attempts a MongoDB ping. It assumes your existing Streamlit secrets are available to that function. It does not create, update, or delete records.

LIMITATIONS
- Streamlit pages and controls vary by application. The upload tests expect a file uploader on the initial page.
- A successful upload test only verifies that the sample filename appears; it does not prove every cleaning/preprocessing algorithm is mathematically correct.
- Login test needs a dedicated test account and accessible labels that match your login form.
- Database test checks connectivity only, not CRUD correctness or application-specific database permissions.
- Data cleaning, preprocessing, charts, exports, registration, forgot-password, role permissions and other workflows need selectors and expected results tailored to the actual UI. Use Playwright codegen to record interactions:
  npm run codegen
- Never use real customer data or production credentials during testing.
