import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

class FaceDetailPage extends StatefulWidget {
  final String name;

  const FaceDetailPage({super.key, required this.name});

  @override
  State<FaceDetailPage> createState() => _FaceDetailPageState();
}

class _FaceDetailPageState extends State<FaceDetailPage> {
  List<String> images = [];
  bool isLoading = true;

  final baseUrl =
      "https://flyaway-librarian-enunciate.ngrok-free.dev";

  @override
  void initState() {
    super.initState();
    fetchImages();
  }

  Future<void> fetchImages() async {
    try {
      final res = await http.get(
        Uri.parse("$baseUrl/api/faces/${widget.name}/images"),
      );

      if (res.statusCode == 200) {
        final data = jsonDecode(res.body);

        setState(() {
          images = List<String>.from(data);
        });
      }
    } catch (e) {
      print("Error: $e");
    }

    setState(() => isLoading = false);
  }

  /// 🔥 DELETE
  Future<void> deleteFace() async {
    final confirm = await showDialog(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text("Xóa người"),
        content: Text("Bạn chắc chắn muốn xóa ${widget.name}?"),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text("Huỷ"),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text("Xoá"),
          ),
        ],
      ),
    );

    if (confirm != true) return;

    try {
      final res = await http.delete(
        Uri.parse("$baseUrl/api/faces/${widget.name}"),
      );

      if (res.statusCode == 200) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text("Đã xoá")),
        );

        Navigator.pop(context, true); // 🔥 quay lại + reload
      } else {
        throw Exception("Delete failed");
      }
    } catch (e) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Lỗi: $e")),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final avatarUrl = "$baseUrl/api/faces/${widget.name}";

    return Scaffold(
      backgroundColor: const Color(0xFF0B0F14),
      appBar: AppBar(
        title: Text(widget.name),
        backgroundColor: Colors.black,
        actions: [
          IconButton(
            icon: const Icon(Icons.delete),
            onPressed: deleteFace,
          )
        ],
      ),
      body: isLoading
          ? const Center(child: CircularProgressIndicator())
          : Column(
        children: [
          const SizedBox(height: 20),

          /// 🔥 AVATAR LỚN
          CircleAvatar(
            radius: 60,
            backgroundImage: NetworkImage(avatarUrl),
          ),

          const SizedBox(height: 12),

          /// NAME
          Text(
            widget.name,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 22,
            ),
          ),

          const SizedBox(height: 20),

          /// GRID ẢNH
          Expanded(
            child: GridView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: images.length,
              gridDelegate:
              const SliverGridDelegateWithFixedCrossAxisCount(
                crossAxisCount: 3,
                crossAxisSpacing: 6,
                mainAxisSpacing: 6,
              ),
              itemBuilder: (_, i) {
                return ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: Image.network(
                    "$baseUrl${images[i]}",
                    fit: BoxFit.cover,
                  ),
                );
              },
            ),
          )
        ],
      ),
    );
  }
}