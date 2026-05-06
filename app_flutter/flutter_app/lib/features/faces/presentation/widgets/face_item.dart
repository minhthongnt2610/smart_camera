import 'package:flutter/material.dart';
class FaceItem extends StatelessWidget {
  final String name;
  final String baseUrl;

  const FaceItem({
    super.key,
    required this.name,
    required this.baseUrl,
  });

  @override
  Widget build(BuildContext context) {
    final imageUrl = "$baseUrl/api/faces/$name";

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.05),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Row(
        children: [
          /// 🔥 AVATAR THẬT
          CircleAvatar(
            radius: 22,
            backgroundColor: Colors.grey,
            backgroundImage: NetworkImage(imageUrl),
          ),

          const SizedBox(width: 12),

          /// NAME
          Text(
            name,
            style: const TextStyle(color: Colors.white),
          ),

          const Spacer(),

          const Icon(Icons.chevron_right, color: Colors.white54)
        ],
      ),
    );
  }
}