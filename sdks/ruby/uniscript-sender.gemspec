require_relative "lib/uniscript/version"

Gem::Specification.new do |s|
  s.name = "uniscript-sender"
  s.version = Uniscript::VERSION
  s.summary = "Ruby client for the Uniscript sender API"
  s.authors = ["Uniscript"]
  s.required_ruby_version = ">= 3.1"
  s.files = Dir["lib/**/*.rb", "examples/**/*.rb", "README.md"]
  s.add_dependency "base64", ">= 0.1", "< 1"
end
