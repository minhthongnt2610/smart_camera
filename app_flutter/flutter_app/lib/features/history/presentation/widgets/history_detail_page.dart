import 'package:flutter/material.dart';
import 'package:flutter_app/core/services/history_service.dart';

import '../../data/model/history_model.dart';
class HistoryDetailPage extends StatelessWidget {
  final HistoryModel item;

  const HistoryDetailPage({super.key, required this.item});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(title: const Text("Detail")),
      body: Center(
        child: Column(
          children: [
            Image.network(
              "${HistoryServiceImpl.baseUrl}/api/alerts/${item.fileName}",
            ),
            const SizedBox(height: 10),
            Text(
              item.timestamp,
              style: const TextStyle(color: Colors.white),
            ),
            Text(
              "Track ID: ${item.trackId}",
              style: const TextStyle(color: Colors.white),
            ),
          ],
        ),
      ),
    );
  }
}