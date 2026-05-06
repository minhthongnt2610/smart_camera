class HistoryModel{
  final String fileName;
  final String timestamp;
  final int trackId;

  HistoryModel({
    required this.fileName,
    required this.timestamp,
    required this.trackId,
  });

  factory HistoryModel.fromJson(Map<String, dynamic> json) {
    return HistoryModel(
      fileName: json['filename'] as String,
      timestamp: json['timestamp'] as String,
      trackId: json['track_id'] as int,
    );
  }
}