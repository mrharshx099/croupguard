import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../core/utils/image_type_detector.dart';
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

  Future<void> _pickAndUpload(ImageSource source) async {
    final consented = await _askConsent();
    if (!consented) return;

    final picked = await _picker.pickImage(
      source: source,
      maxWidth: 1280,
      imageQuality: 85,
    );
    if (picked == null || !mounted) return;

    final bytes = await picked.readAsBytes();
    if (!mounted) return;

    final state = context.read<AppState>();
    final detected = detectImageTypeFromBytes(bytes);
    if (detected == null) {
      setState(() {
        _previewBytes = null;
        _uploadResult = null;
      });
      state.setLocalError('unsupported_image_type');
      return;
    }

    setState(() => _previewBytes = bytes);

    final res = await state.uploadLeafPhoto(
      farmId: widget.farm.farmId,
      crop: widget.farm.crop,
      bytes: bytes,
      filename: normalizeLeafFilename(picked.name, detected),
    );
    if (!mounted) return;
    setState(() => _uploadResult = res);
  }

  Widget _buildAnalysisResultCard(
    BuildContext context,
    AppLocalizations l10n,
    Map<String, dynamic> result,
  ) {
    final imageId = (result['imageId'] ?? '').toString();
    final accepted = result['accepted'] == true;
    final reason = result['reason']?.toString();
    final confidence = (result['confidence'] as num?)?.toDouble() ?? 0.0;
    final pct = (confidence * 100).round();
    final predictedLabel = (result['predictedLabel'] ?? '').toString();
    final predictedCrop = (result['predictedCrop'] ?? '').toString();

    if (accepted) {
      final displayLabel = predictedLabel == 'healthy'
          ? l10n.leafHealthyLabel
          : LocalizedRiskText.diseaseName(l10n, predictedLabel);

      return Card(
        color: Colors.teal.shade50,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(Icons.biotech_outlined, color: Colors.teal.shade800),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      l10n.leafAnalysisSuggestionTitle,
                      style: TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 16,
                        color: Colors.teal.shade900,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              Chip(
                avatar: const Icon(Icons.science_outlined, size: 16),
                label: Text(l10n.leafExperimentalBadge),
                visualDensity: VisualDensity.compact,
              ),
              const SizedBox(height: 8),
              Text(
                displayLabel,
                style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 4),
              Text(l10n.leafConfidencePct(pct)),
              if (predictedCrop.isNotEmpty) ...[
                const SizedBox(height: 2),
                Text(
                  l10n.leafPredictedCrop(
                    LocalizedRiskText.cropName(l10n, predictedCrop),
                  ),
                ),
              ],
              const SizedBox(height: 8),
              Text(
                l10n.leafSuggestionNote,
                style: Theme.of(context).textTheme.bodySmall,
              ),
              const SizedBox(height: 6),
              Text(
                l10n.leafImageSavedId(imageId),
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          ),
        ),
      );
    }

    final status = (result['status'] ?? '').toString();

    if (reason == 'low_confidence') {
      return _buildUnsureCard(
        context: context,
        l10n: l10n,
        imageId: imageId,
        color: Colors.amber.shade50,
        accentColor: Colors.amber.shade900,
        icon: Icons.warning_amber_rounded,
        title: l10n.leafRejectedLowConfidenceTitle,
        body: l10n.leafRejectedLowConfidenceBody(pct),
      );
    }

    if (reason == 'wrong_crop') {
      final detectedCropLabel = predictedCrop.isEmpty
          ? '—'
          : LocalizedRiskText.cropName(l10n, predictedCrop);
      final farmCropLabel = LocalizedRiskText.cropName(l10n, widget.farm.crop);

      return _buildUnsureCard(
        context: context,
        l10n: l10n,
        imageId: imageId,
        color: Colors.deepOrange.shade50,
        accentColor: Colors.deepOrange.shade900,
        icon: Icons.error_outline,
        title: l10n.leafRejectedWrongCropTitle,
        body: l10n.leafRejectedWrongCropBody(detectedCropLabel, farmCropLabel),
      );
    }

    if (reason == 'unsupported_crop_diseases' ||
        (status == 'unsure' && reason != 'ml_model_not_trained_yet')) {
      return _buildUnsureCard(
        context: context,
        l10n: l10n,
        imageId: imageId,
        color: Colors.amber.shade50,
        accentColor: Colors.amber.shade900,
        icon: Icons.help_outline,
        title: l10n.leafUnsureUnsupportedTitle,
        body: l10n.leafUnsureUnsupportedBody,
      );
    }

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              l10n.leafImageSavedId(imageId),
              style: const TextStyle(fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 6),
            Text(l10n.leafModelComingSoon),
          ],
        ),
      ),
    );
  }

  Widget _buildUnsureCard({
    required BuildContext context,
    required AppLocalizations l10n,
    required String imageId,
    required Color color,
    required Color accentColor,
    required IconData icon,
    required String title,
    required String body,
  }) {
    return Card(
      color: color,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, color: accentColor),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    title,
                    style: TextStyle(
                      fontWeight: FontWeight.bold,
                      color: accentColor,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Chip(
              avatar: Icon(Icons.help_outline, size: 16, color: accentColor),
              label: Text(l10n.leafUnsureBadge),
              visualDensity: VisualDensity.compact,
            ),
            const SizedBox(height: 8),
            Text(body),
            const SizedBox(height: 6),
            Text(
              l10n.leafImageSavedId(imageId),
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final state = context.watch<AppState>();
    final result = _uploadResult ?? state.attachedLeafAnalysis;
    final showComingSoonChip =
        result == null || result['reason'] == 'ml_model_not_trained_yet';
    final unsupportedNote = widget.farm.crop == 'onion'
        ? l10n.leafUnsupportedOnionNote
        : widget.farm.crop == 'turmeric'
            ? l10n.leafUnsupportedTurmericNote
            : null;

    return Scaffold(
      appBar: AppBar(title: Text(l10n.leafPhotoTitle)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (showComingSoonChip) ...[
            Align(
              alignment: Alignment.centerLeft,
              child: Chip(
                avatar: const Icon(Icons.schedule, size: 18),
                label: Text(l10n.comingSoonLabel),
              ),
            ),
            const SizedBox(height: 12),
          ],
          if (unsupportedNote != null) ...[
            Card(
              color: Colors.blueGrey.shade50,
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(Icons.info_outline, color: Colors.blueGrey.shade700),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            l10n.leafUnsupportedDiseasesTitle,
                            style: TextStyle(
                              fontWeight: FontWeight.w600,
                              color: Colors.blueGrey.shade900,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            unsupportedNote,
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
          ],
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
          if (result != null) _buildAnalysisResultCard(context, l10n, result),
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
