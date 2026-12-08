import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../core/theme/app_theme.dart';
import '../l10n/app_localizations.dart';
import '../models/assessment_model.dart';

class RiskTrendChart extends StatelessWidget {
  final List<AssessmentModel> assessments;

  const RiskTrendChart({super.key, required this.assessments});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final points = <double>[];
    final ordered = assessments.reversed.toList();
    for (final a in ordered) {
      final scores = a.results
          .map((r) => r.score)
          .whereType<double>()
          .toList();
      if (scores.isNotEmpty) {
        points.add(scores.reduce(math.max));
      }
    }

    if (points.isEmpty) {
      return SizedBox(
        height: 120,
        child: Center(
          child: Text(
            l10n.noChartScoresYet,
            textAlign: TextAlign.center,
          ),
        ),
      );
    }

    return SizedBox(
      height: 170,
      width: double.infinity,
      child: CustomPaint(
        painter: _TrendPainter(points),
      ),
    );
  }
}

class _TrendPainter extends CustomPainter {
  final List<double> points;

  _TrendPainter(this.points);

  @override
  void paint(Canvas canvas, Size size) {
    const padLeft = 34.0;
    const padRight = 14.0;
    const padTop = 14.0;
    const padBottom = 22.0;

    final chartW = size.width - padLeft - padRight;
    final chartH = size.height - padTop - padBottom;

    final gridPaint = Paint()
      ..color = Colors.grey.shade300
      ..strokeWidth = 1;

    // Draw threshold guide lines (40, 70) and labels
    for (final level in [0.0, 40.0, 70.0, 100.0]) {
      final y = padTop + chartH * (1 - level / 100.0);
      canvas.drawLine(
        Offset(padLeft, y),
        Offset(size.width - padRight, y),
        gridPaint,
      );
      final tp = TextPainter(
        text: TextSpan(
          text: level.toInt().toString(),
          style: TextStyle(color: Colors.grey.shade700, fontSize: 11),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(canvas, Offset(4, y - tp.height / 2));
    }

    final linePaint = Paint()
      ..color = AppTheme.primaryGreen
      ..strokeWidth = 3
      ..style = PaintingStyle.stroke;

    final path = Path();
    final coords = <Offset>[];
    for (var i = 0; i < points.length; i++) {
      final dx = points.length == 1
          ? padLeft + chartW / 2
          : padLeft + (chartW * i / (points.length - 1));
      final dy = padTop + chartH * (1 - (points[i].clamp(0, 100) / 100.0));
      coords.add(Offset(dx, dy));
      if (i == 0) {
        path.moveTo(dx, dy);
      } else {
        path.lineTo(dx, dy);
      }
    }

    if (coords.length > 1) {
      canvas.drawPath(path, linePaint);
    }

    for (var i = 0; i < coords.length; i++) {
      final score = points[i];
      final dotColor = score >= 70
          ? AppTheme.highRiskColor
          : (score >= 40 ? AppTheme.mediumRiskColor : AppTheme.lowRiskColor);
      canvas.drawCircle(coords[i], 6, Paint()..color = dotColor);
      canvas.drawCircle(
        coords[i],
        6,
        Paint()
          ..color = Colors.white
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _TrendPainter oldDelegate) =>
      oldDelegate.points != points;
}
