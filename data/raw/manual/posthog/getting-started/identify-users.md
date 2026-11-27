---
doc_id: posthog-docs-getting-started-identify-users
source_uri: "https://posthog.com/docs/getting-started/identify-users"
source_group_id: docs-getting-started-identify-users
title: "Identify users"
---
# Identify users

## How identify works

## Best practices when using `identify`

### 1. Call `identify` as soon as you're able to

#### Identify users when the web SDK loads

If your app already knows the signed-in user when you initialize the JavaScript web SDK, the [`loaded` callback](/docs/libraries/js/config) is a convenient place to call `identify`. This identifies the user as soon as the SDK has loaded:

```js-web
posthog.init('<ph_project_token>', {
    api_host: '<ph_client_api_host>',
    defaults: '<ph_posthog_js_defaults>',
    loaded: (posthog) => {
        if (currentUser?.id) {
            posthog.identify(currentUser.id, {
                email: currentUser.email,
                name: currentUser.name,
            })
        }
    },
})
```

In this example, `currentUser` represents user data already available from your authentication system. If your app loads the user asynchronously, call `posthog.identify()` as soon as that data becomes available instead.

### 2. Use unique strings for distinct IDs

### 3. Reset after logout

### 4. Person profiles and properties

### 5. Use deep links between platforms

## Further reading

- [Identifying users docs](/docs/product-analytics/identify)
- [How person processing works](/docs/how-posthog-works/ingestion-pipeline#2-person-processing)
- [An introductory guide to identifying users in PostHog](/tutorials/identifying-users-guide)
