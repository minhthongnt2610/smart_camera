import 'dart:convert';
import 'dart:typed_data';
import 'package:socket_io_client/socket_io_client.dart' as IO;

class SocketService {
  static final SocketService _instance = SocketService._internal();
  factory SocketService() => _instance;

  SocketService._internal();

  late IO.Socket socket;

  /// 🔥 STREAM IMAGE
  Function(Uint8List)? onFrame;

  /// 🔥 ALERT
  Function(dynamic)? onAlert;

  void connect(String url) {
    socket = IO.io(
      url,
      IO.OptionBuilder()
          .setTransports(['websocket'])
          .disableAutoConnect()
          .build(),
    );

    socket.connect();

    socket.onConnect((_) {
      print("✅ Socket connected");
    });

    /// 📺 NHẬN FRAME
    socket.on("camera_frame", (data) {
      try {
        final base64Str = data["frame"];
        final bytes = base64Decode(base64Str);

        if (onFrame != null) {
          onFrame!(bytes);
        }
      } catch (e) {
        print("Decode error: $e");
      }
    });

    /// 🚨 ALERT
    socket.on("alert", (data) {
      if (onAlert != null) {
        onAlert!(data);
      }
    });

    socket.onDisconnect((_) {
      print("❌ Socket disconnected");
    });
  }

  void dispose() {
    socket.dispose();
  }
}