import pytest
from unittest.mock import patch, MagicMock, call
from knowledgekeeper.config import Config
from knowledgekeeper.scheduler import (
    start_scheduler,
    _run_pipeline_sync,
    _send_notify,
    PIPELINE_HOUR,
    PIPELINE_MINUTE,
    NOTIFY_HOUR,
    NOTIFY_MINUTE,
    DIGEST_URL,
)


def test_run_pipeline_sync_calls_asyncio_run(tmp_path):
    """Test that _run_pipeline_sync runs the pipeline and prints stats."""
    cfg = Config(
        repo_path=str(tmp_path / "okf-repo"),
        slack_token="xoxp-test",
        notion_token="secret",
        slack_channels=["general"],
        notion_databases=[],
    )

    with patch("knowledgekeeper.scheduler.asyncio.run") as mock_run, \
         patch("builtins.print") as mock_print:
        mock_run.return_value = {"signals": 5, "proposals": 3, "staged": 2}

        _run_pipeline_sync(cfg)

        mock_run.assert_called_once()
        # Verify print was called with the expected message
        print_calls = [str(call) for call in mock_print.call_args_list]
        assert any("[scheduler] Starting nightly pipeline..." in str(c) for c in print_calls)
        assert any("[scheduler] Pipeline complete:" in str(c) for c in print_calls)


def test_run_pipeline_sync_handles_exception(tmp_path):
    """Test that _run_pipeline_sync handles exceptions gracefully."""
    cfg = Config(
        repo_path=str(tmp_path / "okf-repo"),
        slack_token="xoxp-test",
        notion_token="secret",
        slack_channels=["general"],
        notion_databases=[],
    )

    with patch("knowledgekeeper.scheduler.asyncio.run") as mock_run, \
         patch("builtins.print") as mock_print:
        mock_run.side_effect = Exception("Test error")

        _run_pipeline_sync(cfg)

        mock_run.assert_called_once()
        # Verify error was logged
        print_calls = [str(call) for call in mock_print.call_args_list]
        assert any("[scheduler] Pipeline error:" in str(c) for c in print_calls)


def test_send_notify_retrieves_health_and_sends_dm(tmp_path):
    """Test that _send_notify retrieves health data and sends Slack DM."""
    cfg = Config(
        repo_path=str(tmp_path / "okf-repo"),
        slack_token="xoxp-test",
        notion_token="secret",
        slack_channels=["general"],
        notion_databases=[],
        slack_bot_token="xoxb-test",
        slack_review_channel="review",
    )

    mock_health = {
        "slack": {"last_items_pulled": 10, "last_signals_found": 3},
        "notion": {"last_items_pulled": 5, "last_signals_found": 1},
    }

    with patch("knowledgekeeper.db.store.Store") as mock_store_class, \
         patch("knowledgekeeper.scheduler.send_slack_dm") as mock_send_slack, \
         patch("builtins.print") as mock_print:

        mock_store_instance = MagicMock()
        mock_store_class.return_value = mock_store_instance
        mock_store_instance.get_health.return_value = mock_health

        _send_notify(cfg)

        # Verify Store was instantiated with correct db_path
        expected_db_path = str(tmp_path / "okf-repo" / ".kk" / "state.db")
        mock_store_class.assert_called_once_with(expected_db_path)

        # Verify health was retrieved
        mock_store_instance.get_health.assert_called_once()

        # Verify send_slack_dm was called with correct arguments
        mock_send_slack.assert_called_once_with(cfg, DIGEST_URL, mock_health)

        # Verify print was called
        print_calls = [str(call) for call in mock_print.call_args_list]
        assert any("[scheduler] Morning notification sent." in str(c) for c in print_calls)


def test_send_notify_handles_empty_health():
    """Test that _send_notify handles empty health data."""
    cfg = Config(
        repo_path="/tmp/okf-repo",
        slack_token="xoxp-test",
        notion_token="secret",
        slack_channels=["general"],
        notion_databases=[],
    )

    with patch("knowledgekeeper.db.store.Store") as mock_store_class, \
         patch("knowledgekeeper.scheduler.send_slack_dm") as mock_send_slack, \
         patch("builtins.print"):

        mock_store_instance = MagicMock()
        mock_store_class.return_value = mock_store_instance
        mock_store_instance.get_health.return_value = {}

        _send_notify(cfg)

        mock_send_slack.assert_called_once_with(cfg, DIGEST_URL, {})


def test_start_scheduler_adds_jobs():
    """Test that start_scheduler adds both jobs to the scheduler."""
    cfg = Config(
        repo_path="/tmp/okf-repo",
        slack_token="xoxp-test",
        notion_token="secret",
        slack_channels=["general"],
        notion_databases=[],
    )

    with patch("knowledgekeeper.scheduler.BlockingScheduler") as mock_scheduler_class, \
         patch("builtins.print"):

        mock_scheduler_instance = MagicMock()
        mock_scheduler_class.return_value = mock_scheduler_instance

        # Make start() raise KeyboardInterrupt to exit the function
        mock_scheduler_instance.start.side_effect = KeyboardInterrupt()

        start_scheduler(cfg)

        # Verify BlockingScheduler was instantiated with UTC timezone
        mock_scheduler_class.assert_called_once_with(timezone="UTC")

        # Verify both jobs were added
        assert mock_scheduler_instance.add_job.call_count == 2

        # Verify the first job (pipeline) is configured correctly
        first_call = mock_scheduler_instance.add_job.call_args_list[0]
        assert first_call[0][1] == "cron"
        assert first_call[1]["hour"] == PIPELINE_HOUR
        assert first_call[1]["minute"] == PIPELINE_MINUTE
        assert first_call[1]["id"] == "nightly_pipeline"

        # Verify the second job (notify) is configured correctly
        second_call = mock_scheduler_instance.add_job.call_args_list[1]
        assert second_call[0][1] == "cron"
        assert second_call[1]["hour"] == NOTIFY_HOUR
        assert second_call[1]["minute"] == NOTIFY_MINUTE
        assert second_call[1]["id"] == "morning_notify"

        # Verify scheduler.start() was called
        mock_scheduler_instance.start.assert_called_once()


def test_start_scheduler_handles_keyboard_interrupt():
    """Test that start_scheduler catches KeyboardInterrupt and prints stopped message."""
    cfg = Config(
        repo_path="/tmp/okf-repo",
        slack_token="xoxp-test",
        notion_token="secret",
        slack_channels=["general"],
        notion_databases=[],
    )

    with patch("knowledgekeeper.scheduler.BlockingScheduler") as mock_scheduler_class, \
         patch("builtins.print") as mock_print:

        mock_scheduler_instance = MagicMock()
        mock_scheduler_class.return_value = mock_scheduler_instance
        mock_scheduler_instance.start.side_effect = KeyboardInterrupt()

        start_scheduler(cfg)

        # Verify print was called with stopped message
        print_calls = [str(call) for call in mock_print.call_args_list]
        assert any("[scheduler] Stopped." in str(c) for c in print_calls)


def test_scheduler_constants():
    """Test that scheduler constants have the expected values."""
    assert PIPELINE_HOUR == 22
    assert PIPELINE_MINUTE == 0
    assert NOTIFY_HOUR == 8
    assert NOTIFY_MINUTE == 0
    assert DIGEST_URL == "http://localhost:8080"
