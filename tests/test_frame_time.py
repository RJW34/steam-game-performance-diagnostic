from steam_game_diagnostic.analyzers.frame_time import FrameTimeAnalyzer


def test_frame_time_analyzer_detects_stutter():
    frames = [6.9] * 20 + [30.0] + [7.0] * 20
    result = FrameTimeAnalyzer(target_fps=144).analyze(frames)

    assert result.frame_count == 41
    assert result.fps_average > 100
    assert result.stutter_count >= 1
    assert result.consistency_score < 100


def test_frame_time_analyzer_ignores_tiny_samples():
    result = FrameTimeAnalyzer().analyze([6.9, 7.0])

    assert result.frame_count == 0
    assert result.stutter_count == 0
