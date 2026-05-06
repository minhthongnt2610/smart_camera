import 'package:flutter/material.dart';

// import các màn hình
import '../features/camera/presentation/pages/camera_page.dart';
import '../features/faces/presentation/pages/faces_page.dart';
import '../features/history/presentation/pages/history_page.dart';
// import '../features/history/presentation/pages/history_page.dart';
// import '../features/faces/presentation/pages/faces_page.dart';

class BottomNav extends StatefulWidget {
  const BottomNav({super.key});

  @override
  State<BottomNav> createState() => _BottomNavState();
}

class _BottomNavState extends State<BottomNav> {
  int _currentIndex = 0;

  final List<Widget> _pages = const [
    CameraPage(),
    HistoryPage(),
     FacesPage(),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: IndexedStack(
        index: _currentIndex,
        children: _pages,
      ),

      bottomNavigationBar: BottomNavigationBar(
        currentIndex: _currentIndex,
        onTap: (index) {
          setState(() {
            _currentIndex = index;
          });
        },

        backgroundColor: Colors.black,
        selectedItemColor: Colors.teal,
        unselectedItemColor: Colors.grey,

        type: BottomNavigationBarType.fixed,

        items: const [
          BottomNavigationBarItem(
            icon: Icon(Icons.videocam),
            label: "Camera",
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.history),
            label: "History",
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.person),
            label: "Faces",
          ),
        ],
      ),
    );
  }
}