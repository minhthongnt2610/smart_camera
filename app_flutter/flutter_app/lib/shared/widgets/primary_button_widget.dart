import 'package:flutter/material.dart';

import '../../core/constants/app_colors.dart';
class PrimaryButtonWidget extends StatelessWidget {
  const PrimaryButtonWidget({super.key});

  @override
  Widget build(BuildContext context) {
    return ElevatedButton(
      onPressed: () {},
      child: const Text("Primary Button"),
      style: ElevatedButton.styleFrom(
        shape:
        RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
        backgroundColor: AppColors.primary,
        foregroundColor: Colors.black,
      ),
    );  }
}
