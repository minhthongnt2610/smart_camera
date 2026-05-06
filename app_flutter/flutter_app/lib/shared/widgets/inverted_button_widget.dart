import 'package:flutter/material.dart';
import 'package:flutter_app/core/constants/app_colors.dart';

class InvertedButtonWidget extends StatelessWidget {
  const InvertedButtonWidget({super.key});

  @override
  Widget build(BuildContext context) {
    return ElevatedButton(
      onPressed: () {},
      child: const Text("Inverted Button"),
      style: ElevatedButton.styleFrom(
        shape:
        RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
        backgroundColor: AppColors.secondary,
        foregroundColor: Colors.black,
      ),
    );
  }
}
