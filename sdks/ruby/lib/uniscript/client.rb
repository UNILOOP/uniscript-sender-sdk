module Uniscript
  class Client
    attr_reader :origin, :environment, :client_id

    HOSTS = { "sandbox" => "dev.uniscript.com".freeze, "production" => "app.uniscript.com".freeze }.freeze

    def initialize(origin: nil, key_identifier: nil, secret: nil, environment: "sandbox",
                   client_id: nil, client_secret: nil, timeout: 30, max_retries: 0)
      hosted = HOSTS.fetch(environment) { raise ArgumentError, "Expected sandbox or production" }
      origin ||= "https://#{hosted}"
      @uri = URI.parse(origin)
      host = @uri.hostname&.downcase
      if HOSTS.value?(host) && host != hosted
        raise ArgumentError, "Uniscript host does not match environment"
      end
      local = @uri.is_a?(URI::HTTP) && %w[localhost 127.0.0.1 ::1].include?(@uri.hostname)
      unless (@uri.is_a?(URI::HTTPS) || local) && @uri.host && !@uri.userinfo &&
             !@uri.query && !@uri.fragment && ["", "/"].include?(@uri.path)
        raise ArgumentError, "Use an HTTPS origin without /api (HTTP allowed on loopback)"
      end
      @origin = origin.delete_suffix("/").freeze
      @key_identifier, @secret, @environment = key_identifier, secret, environment
      @client_id, @client_secret = client_id, client_secret
      @timeout, @max_retries = timeout, max_retries
    end

    def inspect = "#<Uniscript::Client origin=#{origin}>"

    def installation(grant)
      raise ArgumentError, "Expected uniscript_hmac grant" unless grant["token_type"] == "uniscript_hmac"

      self.class.new(origin: origin, environment: grant.fetch("environment"),
                     key_identifier: grant.fetch("key_identifier"), secret: grant.fetch("secret"),
                     timeout: @timeout, max_retries: @max_retries)
    end

    EMPTY = Object.new.freeze

    def request(method, path, access, query: {}, body: EMPTY, headers: {}, idempotency_key: nil)
      query = query.transform_keys(&:to_s)
      encoded = Signing.query(query)
      raw = JSON.generate(body) unless body.equal?(EMPTY)
      target = encoded.empty? ? path : "#{path}?#{encoded}"
      attempt = 0
      begin
        req = Net::HTTP.const_get(method.capitalize).new(target, headers)
        req["Accept"] = "application/json"
        req["User-Agent"] = "uniscript-sender-ruby/#{VERSION}"
        req["Idempotency-Key"] = idempotency_key if idempotency_key
        if raw
          req["Content-Type"] = "application/json"
          req.body = raw
        end
        authenticate(req, access, path, encoded, raw.to_s)
        result = perform(req)
        Response.new(result.code.to_i, decode(result), result.each_header.to_h) do |cursor|
          raise ArgumentError, "Pagination requires GET" unless method == "GET"

          request(method, path, access, query: query.merge(cursor), headers: headers)
        end.check!
      rescue ConnectionError, ServerError, RateLimitError => error
        raise unless method == "GET" && attempt < @max_retries

        delay = retry_delay(error, attempt)
        raise if delay > 30

        sleep(delay)
        attempt += 1
        retry
      end
    end

    private

    def retry_delay(error, attempt)
      value = error.retry_after if error.is_a?(APIError)
      return [0.25 * (2**attempt), 5].min unless value
      return value.to_i if value.match?(/\A\d+\z/)

      [Time.httpdate(value) - Time.now, 0].max
    rescue ArgumentError
      Float::INFINITY
    end

    def authenticate(req, access, path, query, body)
      case access
      when :public then return
      when :app
        raise ArgumentError, "OAuth credentials required" if [client_id, @client_secret].any? { |s| s.to_s.empty? }

        req.basic_auth(client_id, @client_secret)
      else
        if [@key_identifier, @secret, environment].any? { |s| s.to_s.empty? }
          raise ArgumentError, "Sender credentials required"
        end
        nonce = SecureRandom.hex(16)
        timestamp = Time.now.getlocal(0).iso8601
        req["X-Uniscript-Key"] = @key_identifier
        req["X-Uniscript-Environment"] = environment
        req["X-Uniscript-Nonce"] = nonce
        req["X-Uniscript-Timestamp"] = timestamp
        req["X-Uniscript-Signature"] = Signing.signature(
          method: req.method, path: path, query: query, body: body, timestamp: timestamp,
          nonce: nonce, environment: environment, secret: @secret
        )
      end
    end

    def perform(req)
      http = Net::HTTP.new(@uri.hostname, @uri.port, nil)
      http.use_ssl = @uri.is_a?(URI::HTTPS)
      http.open_timeout = http.read_timeout = http.write_timeout = @timeout
      http.max_retries = 0
      http.request(req)
    rescue IOError, SystemCallError, SocketError, Timeout::Error, OpenSSL::SSL::SSLError, Net::ProtocolError
      raise ConnectionError, "Uniscript request failed", cause: nil
    end

    def decode(result)
      raw = result.body
      return nil if raw.nil?
      return raw.b unless result.content_type.to_s.end_with?("json")
      return nil if raw.empty?

      JSON.parse(raw)
    rescue JSON::ParserError
      raise InvalidResponseError, "Malformed JSON response", cause: nil
    end
  end

  class Resource
    def initialize(client)
      @client = client
    end

    def segment(id)
      raise ArgumentError, "Invalid path parameter" if ["", ".", ".."].include?(id.to_s)

      Signing.escape(id)
    end
  end
end
