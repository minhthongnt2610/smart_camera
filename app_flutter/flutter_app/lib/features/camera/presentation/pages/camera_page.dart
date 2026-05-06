import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:socket_io_client/socket_io_client.dart' as IO;

import '../widgets/camera_full_screen_page.dart';

class CameraPage extends StatefulWidget {
  const CameraPage({super.key});

  @override
  State<CameraPage> createState() => _CameraPageState();
}

class _CameraPageState extends State<CameraPage> {
  Uint8List? imageBytes;
  bool isConnected = false;
  bool isPlaying = true;

  late IO.Socket socket;

  @override
  void initState() {
    super.initState();

    socket = IO.io(
      'https://flyaway-librarian-enunciate.ngrok-free.dev',
      IO.OptionBuilder()
          .setTransports(['websocket'])
          .disableAutoConnect()
          .build(),
    );

    socket.connect();

    socket.onConnect((_) {
      print("✅ Connected");
      setState(() => isConnected = true);
    });

    socket.onDisconnect((_) {
      print("❌ Disconnected");
      setState(() => isConnected = false);
    });

    /// 📺 nhận frame
    socket.on("camera_frame", (data) {
      if (!isPlaying) return;

      try {
        final bytes = base64Decode(data["frame"]);

        if (!mounted) return;

        setState(() {
          imageBytes = bytes;
        });
      } catch (e) {
        print("Decode error: $e");
      }
    });
  }

  @override
  void dispose() {
    socket.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0D0D0D),
      body: SafeArea(
        child: Column(
          children: [
            /// 🔝 HEADER
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
              child: Row(
                children: [
                  const Icon(Icons.videocam, color: Colors.teal),
                  const SizedBox(width: 8),
                  const Text(
                    "SENTINEL AI",
                    style: TextStyle(
                      color: Colors.teal,
                      fontWeight: FontWeight.bold,
                      fontSize: 16,
                    ),
                  ),
                  const Spacer(),

                  /// trạng thái kết nối
                  Container(
                    padding: const EdgeInsets.symmetric(
                        horizontal: 10, vertical: 5),
                    decoration: BoxDecoration(
                      color: const Color(0xFF1A1A1A),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Row(
                      children: [
                        Container(
                          width: 8,
                          height: 8,
                          decoration: BoxDecoration(
                            color:
                            isConnected ? Colors.green : Colors.red,
                            shape: BoxShape.circle,
                          ),
                        ),
                        const SizedBox(width: 6),
                        Text(
                          isConnected ? "Connected" : "Disconnected",
                          style: const TextStyle(
                              color: Colors.white70, fontSize: 12),
                        ),
                      ],
                    ),
                  ),

                  const SizedBox(width: 10),
                  const Icon(Icons.wifi, color: Colors.teal),
                ],
              ),
            ),

            /// 📺 CAMERA VIEW
            Expanded(
              child: Stack(
                children: [
                  /// VIDEO
                  Container(
                    width: double.infinity,
                    color: Colors.black,
                    child: !isPlaying
                        ? const Center(
                      child: Text(
                        "Paused",
                        style: TextStyle(color: Colors.white54),
                      ),
                    )
                        : imageBytes == null
                        ? const Center(
                      child: CircularProgressIndicator(
                        color: Colors.teal,
                      ),
                    )
                        : Image.memory(
                      imageBytes!,
                      fit: BoxFit.cover,
                      gaplessPlayback: true,
                    ),
                  ),

                  /// 🎛️ CONTROL PANEL
                  Positioned(
                    bottom: 30,
                    left: 20,
                    right: 20,
                    child: Stack(
                      children: [
                        /// nền glass
                        Container(
                          height: 110,
                          decoration: BoxDecoration(
                            color: const Color(0xFF1A1A1A)
                                .withOpacity(0.6),
                            borderRadius: BorderRadius.circular(30),
                            border: Border.all(
                              color:
                              Colors.white.withOpacity(0.08),
                            ),
                          ),
                        ),

                        /// CONTENT
                        SizedBox(
                          height: 110,
                          child: Row(
                            mainAxisAlignment:
                            MainAxisAlignment.spaceBetween,
                            children: [
                              /// fullscreen
                              Padding(
                                padding:
                                const EdgeInsets.only(left: 30),
                                child: IconButton(
                                  icon: const Icon(
                                    Icons.fullscreen_outlined,
                                    size: 26,
                                  ),
                                  color:
                                  Colors.white.withOpacity(0.7),
                                  onPressed: () {
                                    Navigator.push(
                                      context,
                                      MaterialPageRoute(
                                        builder: (_) => const CameraFullScreenPage(),
                                      ),
                                    );

                                  },
                                ),
                              ),

                              /// ▶️ PLAY
                              Stack(
                                alignment: Alignment.center,
                                children: [
                                  Container(
                                    width: 110,
                                    height: 110,
                                    decoration: BoxDecoration(
                                      shape: BoxShape.circle,
                                      color: const Color(
                                        0xFF14B8A6,
                                      ).withOpacity(0.12),
                                    ),
                                  ),
                                  Container(
                                    width: 90,
                                    height: 90,
                                    decoration: BoxDecoration(
                                      shape: BoxShape.circle,
                                      color: const Color(
                                        0xFF14B8A6,
                                      ).withOpacity(0.2),
                                    ),
                                  ),
                                  Container(
                                    width: 70,
                                    height: 70,
                                    decoration:
                                    const BoxDecoration(
                                      shape: BoxShape.circle,
                                      color:
                                      Color(0xFF14B8A6),
                                    ),
                                    child: IconButton(
                                      icon: Icon(
                                        isPlaying
                                            ? Icons.pause
                                            : Icons.play_arrow,
                                        color: Colors.black,
                                        size: 36,
                                      ),
                                      onPressed: () {
                                        setState(() {
                                          isPlaying =
                                          !isPlaying;

                                          if (!isPlaying) {
                                            imageBytes = null;
                                          }
                                        });
                                      },
                                    ),
                                  ),
                                ],
                              ),

                              /// camera icon
                              Padding(
                                padding:
                                const EdgeInsets.only(right: 30),
                                child: IconButton(
                                  icon: const Icon(
                                    Icons.camera_alt_outlined,
                                    size: 26,
                                  ),
                                  color:
                                  Colors.white.withOpacity(0.7),
                                  onPressed: () {},
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}