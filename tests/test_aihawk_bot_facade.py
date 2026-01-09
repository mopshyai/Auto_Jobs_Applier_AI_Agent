import pytest
from unittest.mock import MagicMock
from src.ai_hawk.bot_facade import AIHawkBotFacade, AIHawkBotState

class TestAIHawkBotFacade:

    @pytest.fixture
    def mock_login_component(self):
        return MagicMock()

    @pytest.fixture
    def mock_apply_component(self):
        return MagicMock()

    @pytest.fixture
    def bot_facade(self, mock_login_component, mock_apply_component):
        return AIHawkBotFacade(mock_login_component, mock_apply_component)

    def test_initial_state(self, bot_facade):
        assert isinstance(bot_facade.state, AIHawkBotState)
        assert bot_facade.state.credentials_set is False
        assert bot_facade.state.api_key_set is False
        assert bot_facade.state.job_application_profile_set is False
        assert bot_facade.state.gpt_answerer_set is False
        assert bot_facade.state.parameters_set is False
        assert bot_facade.state.logged_in is False

    def test_set_job_application_profile_and_resume(self, bot_facade):
        profile = MagicMock()
        resume = MagicMock()
        bot_facade.set_job_application_profile_and_resume(profile, resume)

        assert bot_facade.job_application_profile == profile
        assert bot_facade.resume == resume
        assert bot_facade.state.job_application_profile_set is True

    def test_set_job_application_profile_and_resume_empty(self, bot_facade):
        with pytest.raises(ValueError, match="Job application profile cannot be empty"):
            bot_facade.set_job_application_profile_and_resume(None, MagicMock())

        with pytest.raises(ValueError, match="Resume cannot be empty"):
            bot_facade.set_job_application_profile_and_resume(MagicMock(), None)

    def test_set_gpt_answerer_and_resume_generator(self, bot_facade):
        profile = MagicMock()
        resume = MagicMock()
        bot_facade.set_job_application_profile_and_resume(profile, resume)

        gpt_answerer = MagicMock()
        resume_generator = MagicMock()

        bot_facade.set_gpt_answerer_and_resume_generator(gpt_answerer, resume_generator)

        gpt_answerer.set_job_application_profile.assert_called_with(profile)
        gpt_answerer.set_resume.assert_called_with(resume)
        bot_facade.apply_component.set_gpt_answerer.assert_called_with(gpt_answerer)
        bot_facade.apply_component.set_resume_generator_manager.assert_called_with(resume_generator)
        assert bot_facade.state.gpt_answerer_set is True

    def test_set_gpt_answerer_without_profile(self, bot_facade):
        gpt_answerer = MagicMock()
        resume_generator = MagicMock()

        with pytest.raises(ValueError, match="Job application profile and resume must be set before proceeding"):
            bot_facade.set_gpt_answerer_and_resume_generator(gpt_answerer, resume_generator)

    def test_set_parameters(self, bot_facade):
        parameters = {'some': 'param'}
        bot_facade.set_parameters(parameters)

        assert bot_facade.parameters == parameters
        bot_facade.apply_component.set_parameters.assert_called_with(parameters)
        assert bot_facade.state.credentials_set is True
        assert bot_facade.state.parameters_set is True

    def test_set_parameters_empty(self, bot_facade):
        with pytest.raises(ValueError, match="Parameters cannot be empty"):
            bot_facade.set_parameters(None)

    def test_start_login(self, bot_facade):
        bot_facade.state.credentials_set = True
        bot_facade.start_login()

        bot_facade.login_component.start.assert_called_once()
        assert bot_facade.state.logged_in is True

    def test_start_login_fails_without_credentials(self, bot_facade):
        with pytest.raises(ValueError, match="Credentials set must be set before proceeding"):
            bot_facade.start_login()

    def test_start_apply(self, bot_facade):
        # Setup required state
        bot_facade.state.logged_in = True
        bot_facade.state.job_application_profile_set = True
        bot_facade.state.gpt_answerer_set = True
        bot_facade.state.parameters_set = True

        bot_facade.start_apply()

        bot_facade.apply_component.start_applying.assert_called_once()

    def test_start_apply_fails_invalid_state(self, bot_facade):
        # Only set some state
        bot_facade.state.logged_in = True

        with pytest.raises(ValueError):
            bot_facade.start_apply()

    def test_start_collect_data(self, bot_facade):
        # Setup required state
        bot_facade.state.logged_in = True
        bot_facade.state.job_application_profile_set = True
        bot_facade.state.gpt_answerer_set = True
        bot_facade.state.parameters_set = True

        bot_facade.start_collect_data()

        bot_facade.apply_component.start_collecting_data.assert_called_once()
