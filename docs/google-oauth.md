# Google OAuth setup

The app uses Supabase Auth with the Google provider. No Google client secret is stored in this repository.

## Google Cloud Console

1. Create or select a Google Cloud project.
2. Configure the OAuth consent screen for the intended audience and add the app name and support email.
3. Create an OAuth 2.0 Client ID with application type **Web application**.
4. Add this authorized redirect URI exactly:

```text
https://<SUPABASE_PROJECT_REF>.supabase.co/auth/v1/callback
```

For a custom Supabase domain, use that project's Auth callback hostname instead. Do not use the app URL as Google's provider callback.
5. Keep the generated client ID and client secret private.

## Supabase Authentication

In Supabase Authentication → Providers → Google:

- Enable Google.
- Paste the Google client ID and client secret.
- Save the provider configuration.
- In Authentication → URL Configuration, add the deployed app URL and preview URL(s) to the allowed redirect URLs, for example:

```text
https://<DEPLOYED_APP_HOST>/auth/callback
https://<PREVIEW_HOST>/auth/callback
```

The app passes a safe, same-origin `next` path through `/auth/callback`; external URLs and protocol-relative URLs are rejected and replaced with `/dashboard`. In deployed/v0 preview environments, do not add `http://localhost` to Supabase Authentication → URL Configuration or use it as a production `SITE_URL`. Keep localhost only in the local-development allowlist. The callback prefers the platform-forwarded host and Vercel deployment URL, with localhost as a fallback only for intentional local development.

## Verification

Use the login or sign-up page, click **Continue with Google**, complete consent, and confirm that the browser returns to the requested protected path. Supabase creates the auth user; the existing `on_auth_user_created_learner` trigger provisions the matching `learner_<auth-user-uuid>` row. If the trigger migration is not applied, OAuth authentication can succeed while learner provisioning still fails; apply the existing learner provisioning fix before testing profile-backed features.
