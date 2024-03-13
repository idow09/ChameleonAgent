from chameleon_agent.utils import SingletonMeta


class PreferencesProvider(metaclass=SingletonMeta):
    def __init__(self):
        self.preferences = {}

    def set_preference(self, key: str, value):
        self.preferences[key] = value

    def get_preference(self, key: str):
        return self.preferences.get(key, None)

    def get_preferences(self):
        return self.preferences

    def set_preferences(self, preferences: dict):
        self.preferences = preferences

    def clear_preferences(self):
        self.preferences = {}

    def delete_preference(self, key: str):
        self.preferences.pop(key, None)
