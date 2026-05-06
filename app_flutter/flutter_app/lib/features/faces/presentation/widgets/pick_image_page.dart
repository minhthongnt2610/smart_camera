import 'dart:io';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:http/http.dart' as http;

class PickFacePage extends StatefulWidget {
  const PickFacePage({super.key});

  @override
  State<PickFacePage> createState() => _PickFacePageState();
}

class _PickFacePageState extends State<PickFacePage> {
  List<File> images = [];
  final picker = ImagePicker();
  final TextEditingController nameController = TextEditingController();

  bool isUploading = false;
  int currentUpload = 0;

  /// 🎯 CHỌN NHIỀU ẢNH
  Future<void> pickImages() async {
    final pickedFiles = await picker.pickMultiImage(imageQuality: 80);

    if (pickedFiles.isNotEmpty) {
      setState(() {
        images = pickedFiles.map((e) => File(e.path)).toList();
      });
    }
  }

  /// 🎯 UPLOAD
  Future<void> uploadImages() async {
    if (images.isEmpty || nameController.text.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Thiếu tên hoặc ảnh")),
      );
      return;
    }

    setState(() {
      isUploading = true;
      currentUpload = 0;
    });

    const url =
        "https://flyaway-librarian-enunciate.ngrok-free.dev/api/faces";

    try {
      for (int i = 0; i < images.length; i++) {
        var request = http.MultipartRequest('POST', Uri.parse(url));

        request.fields['name'] = nameController.text;

        request.files.add(
          await http.MultipartFile.fromPath('image', images[i].path),
        );

        await request.send();

        setState(() {
          currentUpload = i + 1;
        });
      }

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Upload thành công")),
      );

      Navigator.pop(context, true);
    } catch (e) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Lỗi upload: $e")),
      );
    }

    setState(() {
      isUploading = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0B0F14),
      appBar: AppBar(
        title: const Text("Add Face"),
        backgroundColor: Colors.black,
      ),
      body: Stack(
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              children: [
                /// INPUT NAME
                TextField(
                  controller: nameController,
                  style: const TextStyle(color: Colors.white),
                  decoration: InputDecoration(
                    hintText: "Nhập tên...",
                    hintStyle: const TextStyle(color: Colors.white54),
                    filled: true,
                    fillColor: Colors.white.withOpacity(0.05),
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                ),

                const SizedBox(height: 20),

                /// PREVIEW GRID
                GestureDetector(
                  onTap: pickImages,
                  child: Container(
                    height: 200,
                    decoration: BoxDecoration(
                      color: Colors.white.withOpacity(0.05),
                      borderRadius: BorderRadius.circular(16),
                    ),
                    child: images.isEmpty
                        ? const Center(
                      child: Text(
                        "Chọn nhiều ảnh",
                        style: TextStyle(color: Colors.white54),
                      ),
                    )
                        : GridView.builder(
                      padding: const EdgeInsets.all(8),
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
                          child: Image.file(
                            images[i],
                            fit: BoxFit.cover,
                          ),
                        );
                      },
                    ),
                  ),
                ),

                const SizedBox(height: 20),

                /// BUTTON
                ElevatedButton(
                  onPressed: isUploading ? null : uploadImages,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.teal,
                    minimumSize: const Size(double.infinity, 50),
                  ),
                  child: isUploading
                      ? const SizedBox(
                    height: 20,
                    width: 20,
                    child: CircularProgressIndicator(
                      color: Colors.white,
                      strokeWidth: 2,
                    ),
                  )
                      : const Text("Upload tất cả"),
                ),
              ],
            ),
          ),

          /// 🔥 FULL SCREEN LOADING
          if (isUploading)
            Container(
              color: Colors.black.withOpacity(0.7),
              child: Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const CircularProgressIndicator(),
                    const SizedBox(height: 16),
                    Text(
                      "Uploading $currentUpload/${images.length}",
                      style: const TextStyle(color: Colors.white),
                    ),
                  ],
                ),
              ),
            ),
        ],
      ),
    );
  }
}