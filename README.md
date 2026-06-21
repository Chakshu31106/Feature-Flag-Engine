# Flutter Feature Flag SDK

A lightweight Flutter SDK for the Self-Hosted Feature Flag & Remote Configuration Engine.

## Features

- Feature flag evaluation
- Remote configuration retrieval
- In-memory caching
- Automatic polling refresh
- Offline-safe reads
- Simple integration

---

## Installation / Setup

Add the SDK to your Flutter project:

```yaml
dependencies:
  flutter_sdk:
    path: ../flutter_sdk
```

Run:

```bash
flutter pub get
```

---

## Initialization

```dart
await FeatureFlags.initialize();
```

---

## Check Feature Flags

```dart
final enabled =
    await FeatureFlags.isEnabled(
      "new_checkout_flow",
    );
```

---

## Get Remote Config

```dart
final welcomeMessage =
    await FeatureFlags.getConfig(
      "welcome_message",
    );
```

---

## Refresh Cache

```dart
await FeatureFlags.refresh();
```

---

## Cleanup

```dart
FeatureFlags.dispose();
```

---

## Backend Requirements

The SDK expects the backend API to expose:

```text
GET /flags
GET /configs
```

Default backend URL:

```text
http://localhost:8000
```

---

## Example

See:

```text
example_app/
```

for a complete working integration.