class RemoteConfig {
  final String key;
  final String value;
  final String valueType;

  const RemoteConfig({
    required this.key,
    required this.value,
    required this.valueType,
  });

  factory RemoteConfig.fromJson(
    Map<String, dynamic> json,
  ) {
    return RemoteConfig(
      key: json["key"],
      value: json["value"],
      valueType: json["value_type"],
    );
  }
}