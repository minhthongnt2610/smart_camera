import 'package:flutter/material.dart';
import 'package:flutter_app/core/constants/app_colors.dart';
class OutlinedButtonWidget extends StatelessWidget {
  const OutlinedButtonWidget({super.key});

  @override
  Widget build(BuildContext context) {
    return ElevatedButton(
      onPressed: () {},
      child: const Text("Outlined Button"),
      style: ElevatedButton.styleFrom(
        shape:
        RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
        backgroundColor: AppColors.neutral,
        foregroundColor: Colors.white,
        side: const BorderSide(color: Colors.grey, width: 2),
      ),
    );  }
}
