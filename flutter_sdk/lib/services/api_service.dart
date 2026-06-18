import 'dart:convert';

import 'package:http/http.dart' as http;

class ApiService {
  static const String baseUrl =
      "http://localhost:8000";

  static Future<dynamic> get(
    String path,
  ) async {
    final response = await http.get(
      Uri.parse("$baseUrl$path"),
    );

    if (response.statusCode != 200) {
      throw Exception(
        "API request failed: ${response.statusCode}",
      );
    }

    return jsonDecode(response.body);
  }
}