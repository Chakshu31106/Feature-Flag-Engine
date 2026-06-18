

import 'services/api_service.dart';

class FeatureFlags {
  static final Map<String, bool> _flagCache = {};

  static final Map<String, String> _configCache = {};

  static Future<void> initialize() async {
    await refresh();
  }

  static Future<void> refresh() async {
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
}