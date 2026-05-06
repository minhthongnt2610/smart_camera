import 'package:flutter/material.dart';
import 'package:flutter_app/core/services/history_service.dart';
import 'package:flutter_app/features/history/data/model/history_model.dart';
class HistoryCard extends StatelessWidget {
  final HistoryModel item;

  const HistoryCard({super.key, required this.item});

  @override
  Widget build(BuildContext context) {
    final isStranger = true; // 🔥 backend chưa có field → tạm set

    return ClipRRect(
      borderRadius: BorderRadius.circular(18),
      child: Stack(
        children: [
          /// IMAGE
          Positioned.fill(
            child: Image.network(
              "${HistoryServiceImpl.baseUrl}/api/alerts/${item.fileName}",
              fit: BoxFit.cover,
            ),
          ),

          /// GRADIENT
          Positioned.fill(
            child: Container(
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  colors: [
                    Colors.transparent,
                    Colors.black.withOpacity(0.8)
                  ],
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                ),
              ),
            ),
          ),

          /// BADGE
          Positioned(
            top: 10,
            left: 10,
            child: Container(
              padding:
              const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: isStranger ? Colors.red : Colors.teal,
                borderRadius: BorderRadius.circular(20),
              ),
              child: Text(
                isStranger ? "STRANGER" : "RECOGNIZED",
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 10,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ),
          ),

          /// TIME + LABEL
          Positioned(
            bottom: 10,
            left: 10,
            right: 10,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  _formatTime(item.timestamp),
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 2),
                const Text(
                  "TODAY • CAMERA",
                  style: TextStyle(
                    color: Colors.white54,
                    fontSize: 10,
                  ),
                )
              ],
            ),
          )
        ],
      ),
    );
  }

  String _formatTime(String iso) {
    try {
      final dt = DateTime.parse(iso);
      return "${dt.hour.toString().padLeft(2, '0')}:${dt.minute.toString().padLeft(2, '0')}";
    } catch (e) {
      return "--:--";
    }
  }
}