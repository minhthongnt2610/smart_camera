import 'package:flutter/material.dart';
import 'package:flutter_app/core/services/history_service.dart';
import 'package:flutter_app/features/history/data/model/history_model.dart';

import '../widgets/history_card.dart';
import '../widgets/history_detail_page.dart';

class HistoryPage extends StatefulWidget {
  const HistoryPage({super.key});

  @override
  State<HistoryPage> createState() => _HistoryPageState();
}

class _HistoryPageState extends State<HistoryPage> {
  late Future<List<HistoryModel>> futureHistory;

  @override
  void initState() {
    super.initState();
    futureHistory = HistoryServiceImpl().fetchHistory();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0B0F14),
      body: SafeArea(
        child: Column(
          children: [
            /// 🔝 HEADER
            Padding(
              padding: const EdgeInsets.all(16),
              child: Row(
                children: const [
                  Icon(Icons.videocam, color: Colors.teal),
                  SizedBox(width: 8),
                  Text(
                    "SENTINEL AI",
                    style: TextStyle(
                      color: Colors.teal,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ],
              ),
            ),

            /// TITLE
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Row(
                children: [
                  const Text(
                    "History",
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 26,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const Spacer(),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 6,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white.withOpacity(0.08),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: const Text(
                      "FILTER",
                      style: TextStyle(color: Colors.white70, fontSize: 12),
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 10),

            /// LIST
            Expanded(
              child: FutureBuilder<List<HistoryModel>>(
                future: futureHistory,
                builder: (context, snapshot) {
                  if (snapshot.connectionState == ConnectionState.waiting) {
                    return const Center(child: CircularProgressIndicator());
                  }

                  if (snapshot.hasError) {
                    return Center(
                      child: Text(
                        snapshot.error.toString(),
                        style: const TextStyle(color: Colors.red),
                      ),
                    );
                  }

                  final items = snapshot.data!;

                  return RefreshIndicator(
                    onRefresh: () async {
                      setState(() {
                        futureHistory = HistoryServiceImpl().fetchHistory();
                      });
                    },
                    child: GridView.builder(
                      padding: const EdgeInsets.all(16),
                      itemCount: items.length,
                      gridDelegate:
                          const SliverGridDelegateWithFixedCrossAxisCount(
                            crossAxisCount: 2,
                            crossAxisSpacing: 12,
                            mainAxisSpacing: 12,
                            childAspectRatio: 0.75,
                          ),
                      itemBuilder: (context, index) {
                        final item = items[index];

                        return GestureDetector(
                          onTap: (){
                            Navigator.push(
                              context,
                              MaterialPageRoute(
                                builder: (context) => HistoryDetailPage(item: item),
                              ),
                            );
                          },
                            child: HistoryCard(item: item));
                      },
                    ),
                  );
                },
              ),
            ),

            /// LOAD MORE
            Padding(
              padding: const EdgeInsets.all(12),
              child: TextButton(
                onPressed: () {},
                child: const Text(
                  "LOAD PREVIOUS HISTORY",
                  style: TextStyle(color: Colors.teal, fontSize: 12),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
