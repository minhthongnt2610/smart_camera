import 'dart:convert';

import 'package:flutter_app/features/history/data/model/history_model.dart';
import 'package:http/http.dart' as http;

abstract class HistoryService {
  Future<List<HistoryModel>> fetchHistory();
}

class HistoryServiceImpl implements HistoryService {
  static final String baseUrl = "https://flyaway-librarian-enunciate.ngrok-free.dev";

  @override
  Future<List<HistoryModel>> fetchHistory() async {
    final url = Uri.parse("$baseUrl/api/alerts");
    print("👉 CALL API: $url");
    final response = await http.get(url);

    if (response.statusCode != 200) {
      throw Exception("Failed to load history");
    }
    final List<dynamic> jsonList = jsonDecode(response.body);
    final data = jsonList.map((json) => HistoryModel.fromJson(json)).toList();
    return data;
  }


}
