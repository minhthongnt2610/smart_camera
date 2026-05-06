import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:socket_io_client/socket_io_client.dart' as IO;

class CameraFullScreenPage extends StatefulWidget {
  const CameraFullScreenPage({super.key});

  @override
  State<CameraFullScreenPage> createState() =>
      _CameraFullScreenPageState();
}

class _CameraFullScreenPageState extends State<CameraFullScreenPage> {
  Uint8List? imageBytes;
  bool isConnected = false;

  late IO.Socket socket;

  @override
  void initState() {
    super.initState();

    /// 🔥 FULL SCREEN (ẩn status bar)
    SystemChrome.setEnabledSystemUIMode(
      SystemUiMode.immersiveSticky,
    );

    socket = IO.io(
      'https://flyaway-librarian-enunciate.ngrok-free.dev',
      IO.OptionBuilder()
          .setTransports(['websocket'])
          .disableAutoConnect()
          .build(),
    );

    socket.connect();

    socket.onConnect((_) {
      setState(() => isConnected = true);
    });

    socket.onDisconnect((_) {
      setState(() => isConnected = false);
    });

    /// 📺 nhận frame realtime
    socket.on("camera_frame", (data) {
      try {
        final bytes = base64Decode(data["frame"]);

        if (!mounted) return;

        setState(() {
          imageBytes = bytes;
        });
      } catch (_) {}
    });
  }

  @override
  void dispose() {
    socket.dispose();

    /// 🔥 restore UI
    SystemChrome.setEnabledSystemUIMode(
      SystemUiMode.edgeToEdge,
    );

    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,

      body: Stack(
        children: [
          /// 📺 VIDEO FULL
          Positioned.fill(
            child: imageBytes == null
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

          /// 🔥 BACK BUTTON
          Positioned(
            top: 40,
            left: 16,
            child: IconButton(
              icon: const Icon(
                Icons.arrow_back,
                color: Colors.white,
                size: 28,
              ),
              onPressed: () => Navigator.pop(context),
            ),
          ),

          /// 🔥 STATUS CONNECT
          Positioned(
            top: 40,
            right: 16,
            child: Row(
              children: [
                Container(
                  width: 10,
                  height: 10,
                  decoration: BoxDecoration(
                    color: isConnected
                        ? Colors.green
                        : Colors.red,
                    shape: BoxShape.circle,
                  ),
                ),
                const SizedBox(width: 6),
                Text(
                  isConnected ? "LIVE" : "OFFLINE",
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 12,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}