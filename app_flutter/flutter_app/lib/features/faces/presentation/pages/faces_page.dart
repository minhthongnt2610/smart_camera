import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:flutter_app/features/faces/presentation/widgets/pick_image_page.dart';

import '../widgets/face_detail_page.dart';

class FacesPage extends StatefulWidget {
  const FacesPage({super.key});

  @override
  State<FacesPage> createState() => _FacesPageState();
}

class _FacesPageState extends State<FacesPage> {
  List<String> faces = [];
  bool isLoading = true;
  String search = "";

  final String baseUrl =
      "https://flyaway-librarian-enunciate.ngrok-free.dev";

  @override
  void initState() {
    super.initState();
    fetchFaces();
  }

  /// 🔥 LOAD API
  Future<void> fetchFaces() async {
    setState(() => isLoading = true);

    try {
      final res = await http.get(Uri.parse("$baseUrl/api/faces"));

      if (res.statusCode == 200) {
        final List data = jsonDecode(res.body);

        setState(() {
          faces = data.cast<String>();
        });
      }
    } catch (e) {
      print("Error load faces: $e");
    }

    setState(() => isLoading = false);
  }

  @override
  Widget build(BuildContext context) {
    final filtered =
    faces.where((e) => e.toLowerCase().contains(search.toLowerCase())).toList();

    return Scaffold(
      backgroundColor: const Color(0xFF0B0F14),

      /// ➕ ADD
      floatingActionButton: FloatingActionButton(
        backgroundColor: Colors.teal,
        child: const Icon(Icons.add, color: Colors.black),
        onPressed: () async {
          final result = await Navigator.push(
            context,
            MaterialPageRoute(
              builder: (_) => const PickFacePage(),
            ),
          );

          if (result == true) {
            fetchFaces();
          }
        },
      ),

      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: fetchFaces, // 🔥 kéo xuống reload
          child: Column(
            children: [
              /// HEADER
              Padding(
                padding: const EdgeInsets.all(16),
                child: Row(
                  children: const [
                    Icon(Icons.videocam, color: Colors.teal),
                    SizedBox(width: 8),
                    Text("SENTINEL AI",
                        style: TextStyle(color: Colors.teal)),
                  ],
                ),
              ),

              /// TITLE
              const Padding(
                padding: EdgeInsets.symmetric(horizontal: 16),
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: Text(
                    "FACES",
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 26,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
              ),

              const SizedBox(height: 12),

              /// STATS
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: Row(
                  children: [
                    _statBox(
                        "RECOGNIZED", "${faces.length} PEOPLE", Colors.teal),
                  ],
                ),
              ),

              const SizedBox(height: 12),

              /// SEARCH
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: TextField(
                  style: const TextStyle(color: Colors.white),
                  onChanged: (val) {
                    setState(() {
                      search = val;
                    });
                  },
                  decoration: InputDecoration(
                    hintText: "Search people...",
                    hintStyle: const TextStyle(color: Colors.white54),
                    filled: true,
                    fillColor: Colors.white.withOpacity(0.05),
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(14),
                      borderSide: BorderSide.none,
                    ),
                    prefixIcon:
                    const Icon(Icons.search, color: Colors.white54),
                  ),
                ),
              ),

              const SizedBox(height: 10),

              /// 🔥 LIST
              Expanded(
                child: isLoading
                    ? const Center(child: CircularProgressIndicator())
                    : filtered.isEmpty
                    ? const Center(
                  child: Text(
                    "No faces",
                    style: TextStyle(color: Colors.white54),
                  ),
                )
                    : ListView.builder(
                  padding: const EdgeInsets.all(16),
                  itemCount: filtered.length,
                  itemBuilder: (context, index) {
                    final name = filtered[index];

                    return GestureDetector(
                      onTap: () {
                        Navigator.push(
                          context,
                          MaterialPageRoute(
                            builder: (_) => FaceDetailPage(name: name),
                          ),
                        );
                      },
                      child: FaceItem(
                        name: name,
                        baseUrl: baseUrl,
                      ),
                    );
                  },
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  /// 📊 STAT BOX
  static Widget _statBox(String title, String value, Color color) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: Colors.white.withOpacity(0.05),
          borderRadius: BorderRadius.circular(16),
        ),
        child: Column(
          children: [
            Text(title, style: const TextStyle(color: Colors.white54)),
            const SizedBox(height: 6),
            Text(
              value,
              style: TextStyle(color: color, fontWeight: FontWeight.bold),
            ),
          ],
        ),
      ),
    );
  }
}

/// 🔥 ITEM UI (CÓ AVATAR THẬT)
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
          /// 🔥 AVATAR THẬT + FALLBACK
          CircleAvatar(
            radius: 22,
            backgroundColor: Colors.grey,
            backgroundImage: NetworkImage(imageUrl),
            onBackgroundImageError: (_, __) {},
            child: Text(
              name[0].toUpperCase(),
              style: const TextStyle(color: Colors.black),
            ),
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