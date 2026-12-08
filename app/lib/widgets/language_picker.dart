import 'package:flutter/material.dart';

class LanguagePicker extends StatelessWidget {
  final String selectedCode;
  final ValueChanged<String> onChanged;

  const LanguagePicker({
    super.key,
    required this.selectedCode,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    return SegmentedButton<String>(
      segments: const [
        ButtonSegment(value: 'en', label: Text('English')),
        ButtonSegment(value: 'mr', label: Text('मराठी')),
        ButtonSegment(value: 'hi', label: Text('हिन्दी')),
      ],
      selected: {selectedCode},
      onSelectionChanged: (set) => onChanged(set.first),
    );
  }
}
