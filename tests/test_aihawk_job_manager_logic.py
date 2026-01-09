import pytest
from unittest.mock import MagicMock, mock_open, patch
from pathlib import Path
import json

from src.ai_hawk.job_manager import AIHawkJobManager, EnvironmentKeys

class TestAIHawkJobManager:

    @pytest.fixture
    def mock_job_portal(self):
        return MagicMock()

    @pytest.fixture
    def job_manager(self, mock_job_portal):
        return AIHawkJobManager(mock_job_portal)

    @pytest.fixture
    def mock_parameters(self, tmp_path):
        return {
            'company_blacklist': ['BadCompany'],
            'title_blacklist': ['BadTitle'],
            'location_blacklist': ['BadLocation'],
            'positions': ['Software Engineer'],
            'locations': ['Remote'],
            'apply_once_at_company': False,
            'uploads': {'resume': '/path/to/resume.pdf'},
            'outputFileDirectory': str(tmp_path)
        }

    def test_environment_keys_initialization(self):
        with patch.dict('os.environ', {'SKIP_APPLY': 'True', 'DISABLE_DESCRIPTION_FILTER': 'False'}):
            env_keys = EnvironmentKeys()
            assert env_keys.skip_apply is True
            assert env_keys.disable_description_filter is False

    def test_set_parameters(self, job_manager, mock_parameters):
        with patch('src.ai_hawk.job_manager.Path.exists', return_value=True):
             job_manager.set_parameters(mock_parameters)

        assert job_manager.company_blacklist == ['BadCompany']
        assert job_manager.title_blacklist == ['BadTitle']
        assert job_manager.location_blacklist == ['BadLocation']
        assert job_manager.positions == ['Software Engineer']
        assert job_manager.locations == ['Remote']
        assert job_manager.output_file_directory == Path(mock_parameters['outputFileDirectory'])
        assert job_manager.resume_path == Path('/path/to/resume.pdf')

        # Check patterns are generated
        assert job_manager.title_blacklist_patterns
        assert job_manager.company_blacklist_patterns
        assert job_manager.location_blacklist_patterns

    def test_set_gpt_answerer(self, job_manager):
        gpt_answerer = MagicMock()
        job_manager.set_gpt_answerer(gpt_answerer)
        assert job_manager.gpt_answerer == gpt_answerer

    def test_set_resume_generator_manager(self, job_manager):
        resume_generator_manager = MagicMock()
        job_manager.set_resume_generator_manager(resume_generator_manager)
        assert job_manager.resume_generator_manager == resume_generator_manager

    def test_is_blacklisted(self, job_manager, mock_parameters):
        with patch('src.ai_hawk.job_manager.Path.exists', return_value=True):
             job_manager.set_parameters(mock_parameters)

        # Test title blacklist
        assert job_manager.is_blacklisted("BadTitle Developer", "Good Company", "link1", "Good Location") is True
        # Test company blacklist
        assert job_manager.is_blacklisted("Good Title", "BadCompany Inc", "link2", "Good Location") is True
        # Test location blacklist
        assert job_manager.is_blacklisted("Good Title", "Good Company", "link3", "BadLocation City") is True
        # Test not blacklisted
        assert job_manager.is_blacklisted("Good Title", "Good Company", "link4", "Good Location") is False

    def test_is_already_applied_to_job(self, job_manager, mock_parameters):
        with patch('src.ai_hawk.job_manager.Path.exists', return_value=True):
             job_manager.set_parameters(mock_parameters)
        job_manager.seen_jobs = ["link1"]

        assert job_manager.is_already_applied_to_job("Title", "Company", "link1") is True
        assert job_manager.is_already_applied_to_job("Title", "Company", "link2") is False

    def test_is_already_applied_to_company(self, job_manager, mock_parameters, tmp_path):
        mock_parameters['apply_once_at_company'] = True
        with patch('src.ai_hawk.job_manager.Path.exists', return_value=True):
            job_manager.set_parameters(mock_parameters)

        # Create success.json with some data
        success_file = tmp_path / "success.json"
        with open(success_file, 'w') as f:
            json.dump([{"company": "AppliedCompany"}], f)

        assert job_manager.is_already_applied_to_company("AppliedCompany") is True
        assert job_manager.is_already_applied_to_company("NewCompany") is False

    def test_is_previously_failed_to_apply(self, job_manager, mock_parameters, tmp_path):
        with patch('src.ai_hawk.job_manager.Path.exists', return_value=True):
            job_manager.set_parameters(mock_parameters)

        # Create failed.json with some data
        failed_file = tmp_path / "failed.json"
        with open(failed_file, 'w') as f:
            json.dump([{"link": "failed_link"}], f)

        assert job_manager.is_previously_failed_to_apply("failed_link") is True
        assert job_manager.is_previously_failed_to_apply("new_link") is False

    def test_write_to_file(self, job_manager, mock_parameters, tmp_path):
        with patch('src.ai_hawk.job_manager.Path.exists', return_value=True):
            job_manager.set_parameters(mock_parameters)

        job = MagicMock()
        job.company = "Company"
        job.title = "Title"
        job.link = "link"
        job.recruiter_link = "recruiter"
        job.location = "location"
        job.resume_path = "/path/to/resume.pdf"

        job_manager.write_to_file(job, "test_output")

        output_file = tmp_path / "test_output.json"
        assert output_file.exists()

        with open(output_file, 'r') as f:
            data = json.load(f)
            assert len(data) == 1
            assert data[0]['company'] == "Company"
            assert data[0]['job_title'] == "Title"

    def test_write_to_file_append(self, job_manager, mock_parameters, tmp_path):
        with patch('src.ai_hawk.job_manager.Path.exists', return_value=True):
            job_manager.set_parameters(mock_parameters)

        job = MagicMock()
        job.company = "Company"
        job.title = "Title"
        job.link = "link"
        job.recruiter_link = "recruiter"
        job.location = "location"
        job.resume_path = "/path/to/resume.pdf"

        # Write first entry
        job_manager.write_to_file(job, "test_output")

        # Write second entry
        job_manager.write_to_file(job, "test_output")

        output_file = tmp_path / "test_output.json"
        with open(output_file, 'r') as f:
            data = json.load(f)
            assert len(data) == 2
