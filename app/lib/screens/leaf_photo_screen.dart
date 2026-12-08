import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import '../l10n/localized_risk_text.dart';
import '../models/farm_model.dart';
import '../state/app_state.dart';

class LeafPhotoScreen extends StatefulWidget {
  final FarmModel farm;

  const LeafPhotoScreen({super.key, required this.farm});

  @override
  State<LeafPhotoScreen> createState() => _LeafPhotoScreenState();
}

class _LeafPhotoScreenState extends State<LeafPhotoScreen> {
  final _picker = ImagePicker();
  Uint8List? _previewBytes;
  Map<String, dynamic>? _uploadResult;

  Future<bool> _askConsent() async {
    final l10n = AppLocalizations.of(context)!;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        icon: const Icon(Icons.camera_alt_outlined, size: 36),
        title: Text(l10n.consentCameraTitle),
        content: Text(l10n.consentCameraBody),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: Text(l10n.cancel),
          ),
          FilledButton(
            onPressed: () => Navigator.of(ctx).pop(true),
            child: Text(l10n.allow),
          ),
        ],
      ),
    );
    return ok == true;
  }

  bool _hasAllowedExtension(String filename) {
    final dot = filename.lastIndexOf('.');
    if (dot < 0 || dot == filename.length - 1) {
      return true; // Let backend inspect MIME type when extension is absent
    }
    final ext = filename.substring(dot + 1).toLowerCase();
    return {'jpg', 'jpeg', 'png'}.contains(ext);
  }

  Future<void> _pickAndUpload(ImageSource source) async {
    final consented = await _askConsent();
    if (!consented) return;

    final picked = await _picker.pickImage(
      source: source,
      maxWidth: 1280,
      imageQuality: 85,
    );
    if (picked == null || !mounted) return;

    final state = context.read<AppState>();
    if (!_hasAllowedExtension(picked.name)) {
      setState(() {
        _previewBytes = null;
        _uploadResult = null;
      });
      state.setLocalError('unsupported_image_type');
      return;
    }

    final bytes = await picked.readAsBytes();
    if (!mounted) return;
    setState(() => _previewBytes = bytes);

    final res = await state.uploadLeafPhoto(
      farmId: widget.farm.farmId,
      crop: widget.farm.crop,
      bytes: bytes,
      filename: picked.name,
    );
    if (!mounted) return;
    setState(() => _uploadResult = res);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final state = context.watch<AppState>();

    return Scaffold(
      appBar: AppBar(title: Text(l10n.leafPhotoTitle)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Chip(
            avatar: const Icon(Icons.schedule, size: 18),
            label: Text(l10n.comingSoonLabel),
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: state.isBusy
                ? null
                : () => _pickAndUpload(ImageSource.camera),
            icon: const Icon(Icons.camera_alt),
            label: Text(l10n.takePhoto),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: state.isBusy
                ? null
                : () => _pickAndUpload(ImageSource.gallery),
            icon: const Icon(Icons.photo_library),
            label: Text(l10n.chooseFromGallery),
          ),
          const SizedBox(height: 16),
          if (_previewBytes != null)
            ClipRRect(
              borderRadius: BorderRadius.circular(14),
              child: Image.memory(
                _previewBytes!,
                height: 220,
                fit: BoxFit.cover,
              ),
            ),
          const SizedBox(height: 16),
          if (_uploadResult != null)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      l10n.leafImageSavedId(
                        (_uploadResult!['imageId'] ?? '').toString(),
                      ),
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 6),
                    Text(l10n.leafModelComingSoon),
                  ],
                ),
              ),
            ),
          if (state.lastError != null)
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.red.shade50,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: Colors.red.shade400),
              ),
              child: Text(
                LocalizedErrorText.format(l10n, state.lastError),
                style: TextStyle(color: Colors.red.shade900),
              ),
            ),
        ],
      ),
    );
  }
}
