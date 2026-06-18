class FeatureFlag {
  final int id;
  final String name;
  final bool enabled;

  const FeatureFlag({
    required this.id,
    required this.name,
    required this.enabled,
  });

  factory FeatureFlag.fromJson(
    Map<String, dynamic> json,
  ) {
    return FeatureFlag(
      id: json["id"],
      name: json["name"],
      enabled: json["enabled"],
    );
  }
}