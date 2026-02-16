# Email Setup Guide for iKamva Assessment Suite

## UWC Gmail Account Configuration

If you're using your UWC Gmail account, follow these steps to configure the email settings. You can use either the `@uwc.ac.za` or `@myuwc.ac.za` email format.

### 1. Email Settings in the Application

Use these exact settings in the Settings → Email tab:

- SMTP Server: `smtp.gmail.com`
- Port: `587`
- Username: Your full UWC email in either format:
  - `username@uwc.ac.za`, or
  - `username@myuwc.ac.za`
  - Example: `ajsmit@uwc.ac.za` or `ajsmit@myuwc.ac.za`
- Use STARTTLS: ✓ (checked)

### 2. Generate an App Password (Required for 2FA Users)

Since UWC Gmail accounts typically have Two-Factor Authentication (2FA) enabled, you'll need to generate an App Password:

1. Go to your Google Account settings:
   - Visit [https://myaccount.google.com/security](https://myaccount.google.com/security)
   - Sign in with your UWC credentials if needed

2. Find "2-Step Verification":
   - Scroll to "Signing in to Google"
   - Click on "2-Step Verification"
   - You may need to sign in again

3. Generate App Password:
   - Scroll to the bottom and find "App passwords"
   - Select "Mail" as the app
   - Select "Other (Custom name)" as the device
   - Enter "iKamva Assessment Suite" as the name
   - Click "Generate"

4. Use the Generated Password:
   - Google will display a 16-character password
   - Copy this password
   - Paste it into the "Password" field in the app's Settings → Email tab
   - Click OK to save

### Common Issues and Solutions

1. **Operation timed out error**:
   - Ensure you're using `smtp.gmail.com` (not uwc.ac.za)
   - Check your internet connection
   - Verify the port number is 587
   - Make sure your institution's network doesn't block SMTP

2. **Authentication failed**:
   - Double-check your email address spelling
   - Ensure you're using an App Password if 2FA is enabled
   - Try generating a new App Password

3. **Connection refused**:
   - Verify your internet connection
   - Check if your institution's firewall allows SMTP traffic
   - Try connecting from a different network

### Testing Your Setup

After configuring your email settings:

1. Click "Settings" in the toolbar
2. Go to the "Email" tab
3. Enter your settings
4. Try sending a test email to yourself first
5. Check your email client for the test message

### Security Note

The App Password is specific to this application and doesn't give access to your Google Account. You can revoke it at any time by:

1. Going to your Google Account security settings
2. Finding "App passwords"
3. Removing the "iKamva Assessment Suite" entry

### Need Help?

If you continue experiencing issues:

1. Verify all settings match exactly as shown above
2. Try generating a new App Password
3. Contact your institution's IT support if network issues persist
4. Check if your account has the necessary permissions to send email 