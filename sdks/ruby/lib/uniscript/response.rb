module Uniscript
  class Error < StandardError; end
  class ConnectionError < Error; end
  class InvalidResponseError < Error; end

  class APIError < Error
    attr_reader :response, :status, :code, :errors, :request_id, :retry_after, :description

    def initialize(response)
      @response = response
      @status = response.status
      payload = response.body.is_a?(Hash) ? response.body : {}
      @code = payload["code"] || payload["error"]
      @description = payload["error_description"] || payload["message"]
      @errors = payload["errors"]
      @request_id = response.meta["request_id"]
      @retry_after = response.headers["retry-after"]
      super("Uniscript HTTP #{@status}")
    end
  end

  class AuthenticationError < APIError; end
  class PermissionError < APIError; end
  class NotFoundError < APIError; end
  class ConflictError < APIError; end
  class ValidationError < APIError; end
  class RateLimitError < APIError; end
  class OAuthError < APIError; end
  class ServerError < APIError; end

  class Response
    attr_reader :status, :body, :headers

    def initialize(status, body, headers = {}, &fetch_page)
      @status, @body, @headers = status, body, headers
      @fetch_page = fetch_page
    end

    def inspect = "#<Uniscript::Response status=#{status}>"
    def data = body.is_a?(Hash) ? body.fetch("data", body) : body
    def meta = body.is_a?(Hash) ? body["meta"] || {} : {}
    def binary? = body.is_a?(String) && body.encoding == Encoding::BINARY

    def check!
      return self if (200..299).cover?(status)

      type = if body.is_a?(Hash) && body["error"]
               OAuthError
             elsif status >= 500
               ServerError
             else
               { 401 => AuthenticationError, 403 => PermissionError, 404 => NotFoundError,
                 409 => ConflictError, 422 => ValidationError, 429 => RateLimitError }.fetch(status, APIError)
             end
      raise type.new(self)
    end

    def auto_paging_each(&block)
      return enum_for(__method__) unless block

      current = self
      seen = {}
      loop do
        current.data.each(&block)
        cursor = current.next_cursor
        break unless cursor && @fetch_page && !seen[cursor]

        seen[cursor] = true
        current = @fetch_page.call(cursor)
      end
    end

    protected

    def next_cursor
      before = meta["next_before"]
      return { "before" => before } if before && !before.to_s.empty?

      page = meta["pagination"] || {}
      number = page["current_page"].to_i
      return { "page" => number + 1 } if number.positive? && number < page["last_page"].to_i

      # Extract only the page parameter, never follow a response-supplied host.
      links = body.is_a?(Hash) && (body["links"] || meta["links"] || page["links"])
      url = links["next"] if links.is_a?(Hash)
      return unless url

      target = URI.decode_www_form(URI.parse(url).query.to_s).to_h["page"].to_i
      { "page" => target } if target > number
    end
  end
end
