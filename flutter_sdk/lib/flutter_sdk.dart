import 'dart:async';
import 'services/api_service.dart';

class FeatureFlags {
  static final Map<String, bool> _flagCache = {};

  static final Map<String, String> _configCache = {};
  static Timer? _pollTimer;
static bool _initialized = false;

 static Future<void> initialize() async {
  if (_initialized) return;

  await refresh();

  _pollTimer = Timer.periodic(
    const Duration(seconds: 15),
    (_) async {
      try {
        await refresh();
      } catch (_) {}
    },
  );

  _initialized = true;
}

  static Future<void> refresh() async {
    _flagCache.clear();
_configCache.clear();
    final flags =
        await ApiService.get("/flags");

    for (final flag in flags) {
      _flagCache[flag["name"]] =
          flag["enabled"];
    }

    final configs =
        await ApiService.get("/configs");

    for (final config in configs) {
      _configCache[config["key"]] =
          config["value"];
    }
  }

  static Future<bool> isEnabled(
    String flagName,
  ) async {
    return _flagCache[flagName] ?? false;
  }

  static Future<String?> getConfig(
    String key,
  ) async {
    return _configCache[key];
  }
static void dispose() {
  _pollTimer?.cancel();
}

}