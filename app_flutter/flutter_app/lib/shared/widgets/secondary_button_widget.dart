import 'package:flutter/material.dart';
import 'package:flutter_app/core/constants/app_colors.dart';
class SecondaryButtonWidget extends StatelessWidget {
  const SecondaryButtonWidget({super.key});

  @override
  Widget build(BuildContext context) {
    return ElevatedButton(
      onPressed: () {},
      child: const Text("Secondary Button"),
      style: ElevatedButton.styleFrom(
        shape:
        RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
        backgroundColor: Colors.grey,
        foregroundColor: Colors.white,
      ),
    );  }
}
